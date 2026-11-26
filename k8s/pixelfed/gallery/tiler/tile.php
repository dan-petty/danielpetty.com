<?php

// Make a Deep Zoom pyramid and a preview of each photo that Pixelfed holds.
//
// The CronJob pixelfed-tiler runs this script in the Pixelfed image, which has PHP and libvips.
// The gallery page (../site) shows a pyramid with OpenSeadragon. Thus a browser loads only the tiles
// in view, and not the full file.
//
// For the photo <TILER_SOURCE>/<path>/<name>.<ext>, the script writes into <TILER_TARGET>/<path>:
//   <name>_files/        the tiles
//   <name>_preview.jpg   a preview with the aspect ratio of the photo
//   <name>.dzi           the Deep Zoom descriptor. It comes last, so it tells that the tiles are complete.
//   <name>.failed        in place of the three, when no loader of libvips can open the file
// The script removes the output of a photo that Pixelfed deleted.

declare(strict_types=1);

require '/var/www/vendor/autoload.php';

use Jcupitt\Vips;

const PHOTO_EXTENSIONS = ['jpg', 'jpeg', 'png', 'webp', 'avif'];
// 510 pixels and 1 pixel of overlap on each side give tiles of 512 pixels at most.
const TILE_SIZE = 510;
const TILE_OVERLAP = 1;
const TILE_QUALITY = 90;
const PREVIEW_HEIGHT = 480;
const PREVIEW_QUALITY = 85;
// The folder for the output of the photo in work. A run that stopped can leave it.
const WORK_FOLDER = '.part';

/**
 * Each photo below the source folder: relative path with no extension => full path.
 *
 * @return array<string, string>
 */
function photos(string $source): array
{
    $found = [];
    $files = new RecursiveIteratorIterator(
        new RecursiveDirectoryIterator($source, FilesystemIterator::SKIP_DOTS)
    );
    foreach ($files as $file) {
        $extension = $file->getExtension();
        $name = $file->getBasename('.' . $extension);
        // Pixelfed stores its own thumbnail as <name>_thumb beside each file.
        if (! $file->isFile() || str_ends_with($name, '_thumb')) {
            continue;
        }
        if (! in_array(strtolower($extension), PHOTO_EXTENSIONS, true)) {
            continue;
        }
        $folder = substr($file->getPath(), strlen($source) + 1);
        $found[ltrim($folder . '/' . $name, '/')] = $file->getPathname();
    }
    ksort($found);

    return $found;
}

/** Open a photo, upright, in sRGB and with no alpha band. */
function load(string $path): Vips\Image
{
    // A sequential read keeps the memory low. A photo that EXIF turns needs random access.
    $image = Vips\Image::newFromFile($path, ['access' => 'sequential']);
    $orientation = $image->typeOf('orientation') === 0 ? 1 : $image->get('orientation');
    if ($orientation !== 1) {
        $image = Vips\Image::newFromFile($path)->autorot();
    }
    // The tiles hold no color profile, so their pixels must be sRGB.
    if ($image->typeOf('icc-profile-data') !== 0) {
        $image = $image->icc_transform('srgb', ['embedded' => true]);
    }
    $image = $image->colourspace('srgb');
    if ($image->hasAlpha()) {
        $image = $image->flatten(['background' => [0, 0, 0]]);
    }

    return $image;
}

/** Remove a folder and its content. */
function removeTree(string $folder): void
{
    if (! is_dir($folder)) {
        return;
    }
    $entries = new RecursiveIteratorIterator(
        new RecursiveDirectoryIterator($folder, FilesystemIterator::SKIP_DOTS),
        RecursiveIteratorIterator::CHILD_FIRST
    );
    foreach ($entries as $entry) {
        $entry->isDir() && ! $entry->isLink() ? rmdir($entry->getPathname()) : unlink($entry->getPathname());
    }
    rmdir($folder);
}

/** Remove each output of one photo. $output is the output path with no extension. */
function removeOutput(string $output): void
{
    foreach (['.dzi', '.failed', '_preview.jpg'] as $suffix) {
        if (is_file($output . $suffix)) {
            unlink($output . $suffix);
        }
    }
    removeTree($output . '_files');
}

/** Write the tiles, the preview and then the descriptor of one photo. */
function tile(Vips\Image $image, string $path, string $work, string $output): void
{
    removeTree($work);
    mkdir($work, 0755, true);
    $image->dzsave($work . '/photo', [
        'suffix' => '.jpg[Q=' . TILE_QUALITY . ']',
        'tile_size' => TILE_SIZE,
        'overlap' => TILE_OVERLAP,
    ]);
    // libvips 8.14 writes the metadata of the photo into this file. The page does not use it.
    if (is_file($work . '/photo_files/vips-properties.xml')) {
        unlink($work . '/photo_files/vips-properties.xml');
    }
    // The width limit is the largest value of libvips, so only the height sets the size. The preview
    // holds no color profile, so libvips converts a photo with a profile to sRGB.
    $preview = ['height' => PREVIEW_HEIGHT, 'size' => 'down', 'export_profile' => 'srgb'];
    Vips\Image::thumbnail($path, 10000000, $preview)
        ->writeToFile($work . '/photo_preview.jpg', ['Q' => PREVIEW_QUALITY, 'strip' => true]);

    if (! is_dir(dirname($output))) {
        mkdir(dirname($output), 0755, true);
    }
    rename($work . '/photo_files', $output . '_files');
    rename($work . '/photo_preview.jpg', $output . '_preview.jpg');
    rename($work . '/photo.dzi', $output . '.dzi');
    removeTree($work);
}

/**
 * Remove the output of each photo that is not in the source folder now.
 *
 * @param  array<string, string>  $photos
 */
function removeOrphans(string $target, array $photos): int
{
    // The tile folders hold most of the files and no descriptor, so the search does not go into them.
    $folders = new RecursiveCallbackFilterIterator(
        new RecursiveDirectoryIterator($target, FilesystemIterator::SKIP_DOTS),
        fn (SplFileInfo $entry): bool => ! ($entry->isDir() && str_ends_with($entry->getFilename(), '_files'))
    );
    $orphans = [];
    foreach (new RecursiveIteratorIterator($folders) as $file) {
        if (! in_array($file->getExtension(), ['dzi', 'failed'], true)) {
            continue;
        }
        $output = substr($file->getPathname(), 0, -strlen('.' . $file->getExtension()));
        if (! isset($photos[substr($output, strlen($target) + 1)])) {
            $orphans[$output] = true;
        }
    }
    foreach (array_keys($orphans) as $output) {
        removeOutput($output);
    }

    return count($orphans);
}

$source = rtrim((string) getenv('TILER_SOURCE'), '/');
$target = rtrim((string) getenv('TILER_TARGET'), '/');
if ($source === '' || $target === '') {
    fwrite(STDERR, "Set TILER_SOURCE and TILER_TARGET.\n");
    exit(2);
}
if (! is_dir($source)) {
    echo "There are no uploads: $source does not exist.\n";
    exit(0);
}
if (! is_dir($target)) {
    mkdir($target, 0755, true);
}

$photos = photos($source);
$work = $target . '/' . WORK_FOLDER;
$tiled = 0;
$unreadable = 0;
foreach ($photos as $relative => $path) {
    $output = $target . '/' . $relative;
    if (is_file($output . '.dzi') || is_file($output . '.failed')) {
        continue;
    }
    try {
        $image = load($path);
    } catch (Vips\Exception $error) {
        // The file is not a photo that libvips can open. The marker stops a new try in each run.
        if (! is_dir(dirname($output))) {
            mkdir(dirname($output), 0755, true);
        }
        file_put_contents($output . '.failed', $error->getMessage());
        fwrite(STDERR, "libvips cannot open $relative: " . trim($error->getMessage()) . "\n");
        $unreadable++;

        continue;
    }
    tile($image, $path, $work, $output);
    echo "tiled $relative\n";
    $tiled++;
}
removeTree($work);
$removed = removeOrphans($target, $photos);

printf("tiled %d, cannot open %d, removed %d, photos %d\n", $tiled, $unreadable, $removed, count($photos));
