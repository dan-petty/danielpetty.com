<?php

// Make a Deep Zoom pyramid and a preview of each photo that Pixelfed holds.
//
// The CronJob pixelfed-tiler runs this script in the Pixelfed image, which has PHP and libvips.
// The gallery page (../site) shows a pyramid with OpenSeadragon. Thus a browser loads only the tiles
// in view, and not the full file.
//
// Settings (environment):
//   TILER_SOURCE  the folder of the uploads of Pixelfed (storage/app/public/m)
//   TILER_TARGET  the folder of the output, which the web server shows
//   TILER_WORK    a folder on the volume of TILER_TARGET that the web server does not show
//
// For the photo <TILER_SOURCE>/<path>/<name>.<ext>, the script writes into <TILER_TARGET>/<path>:
//   <name>_files/        the tiles
//   <name>_preview.jpg   a preview with the aspect ratio of the photo
//   <name>.dzi           the Deep Zoom descriptor. The script writes it last and removes it last.
//   <name>.failed        a marker, while the work on the photo runs and after it failed
// It writes <TILER_TARGET>/accounts.json, the list of the accounts that have files. The page reads
// the posts of these accounts. It removes the output of a photo that Pixelfed deleted.
// It writes <TILER_TARGET>/sizes.json beside that list: the width and the height of each tiled photo
// under the relative path of the photo with no extension. The page gives a tile that ratio before
// its preview loads, and a tile with no entry keeps the ratio 3:2.

declare(strict_types=1);

require '/var/www/vendor/autoload.php';

use Jcupitt\Vips;

// The tiler makes no tiles of a GIF. The page shows a GIF as a plain image.
const PHOTO_EXTENSIONS = ['jpg', 'jpeg', 'png', 'webp', 'avif'];
// 510 pixels and 1 pixel of overlap on each side give tiles of 512 pixels at most.
const TILE_SIZE = 510;
const TILE_OVERLAP = 1;
const TILE_QUALITY = 90;
const PREVIEW_HEIGHT = 480;
const PREVIEW_QUALITY = 85;
// Pixelfed does not write an upload in one step. The tiler reads a file when it is this old.
const SETTLE_SECONDS = 120;
// The time before a new try for a photo that failed.
const RETRY_SECONDS = 86400;
const MARKER_TEXT = "The tiler did not make the tiles of this photo. It tries again after one day.\n"
    . "Delete this file to try again at the next run.\n";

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

/** True when a folder holds a file, at any depth. */
function holdsFile(string $folder): bool
{
    $entries = new RecursiveIteratorIterator(
        new RecursiveDirectoryIterator($folder, FilesystemIterator::SKIP_DOTS)
    );
    foreach ($entries as $entry) {
        if ($entry->isFile()) {
            return true;
        }
    }

    return false;
}

/**
 * The accounts that have files. Pixelfed stores the files of an account below _v2/<account id>.
 * The folder of a deleted account can stay with no file, and it is not in the list.
 *
 * @return list<string>
 */
function accounts(string $source): array
{
    $ids = [];
    foreach (is_dir($source . '/_v2') ? scandir($source . '/_v2') : [] as $name) {
        $name = (string) $name;
        if (ctype_digit($name) && is_dir($source . '/_v2/' . $name) && holdsFile($source . '/_v2/' . $name)) {
            $ids[] = $name;
        }
    }
    sort($ids, SORT_STRING);

    return $ids;
}

/** Open a photo, upright and in sRGB. */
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

    return $image->colourspace('srgb');
}

/**
 * The size list that a run before wrote: relative path with no extension => width and height.
 * An entry that is not two positive numbers is not a size, and the page gives it no ratio.
 *
 * @return array<string, array{width: int, height: int}>
 */
function sizeList(string $file): array
{
    $sizes = json_decode((string) @file_get_contents($file), true);
    if (! is_array($sizes)) {
        return [];
    }
    foreach ($sizes as $relative => $size) {
        if (! is_array($size) || ! is_int($size['width'] ?? null) || ! is_int($size['height'] ?? null)
            || $size['width'] < 1 || $size['height'] < 1) {
            unset($sizes[$relative]);
        }
    }

    return $sizes;
}

/**
 * The width and the height that the Deep Zoom descriptor of a photo holds, or null when the file
 * does not exist or holds no size. The descriptor records the size of the upright photo.
 *
 * @return array{width: int, height: int}|null
 */
function descriptorSize(string $file): ?array
{
    $xml = is_file($file) ? @simplexml_load_file($file) : false;
    if ($xml === false) {
        return null;
    }
    // The descriptor holds a default namespace, and xpath finds its element in any namespace.
    $nodes = $xml->xpath('//*[local-name()="Size"]');
    if ($nodes === false || $nodes === []) {
        return null;
    }
    $width = (int) $nodes[0]['Width'];
    $height = (int) $nodes[0]['Height'];

    return $width > 0 && $height > 0 ? ['width' => $width, 'height' => $height] : null;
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

/**
 * Remove the tiles, the preview and then the descriptor of one photo. $output is the output path
 * with no extension. The descriptor goes last: if the run stops here, the next run finds the
 * descriptor and removes the rest.
 */
function removeOutput(string $output): void
{
    removeTree($output . '_files');
    foreach (['_preview.jpg', '.dzi'] as $suffix) {
        if (is_file($output . $suffix)) {
            unlink($output . $suffix);
        }
    }
}

function move(string $from, string $to): void
{
    if (! rename($from, $to)) {
        throw new RuntimeException('cannot move the output into ' . dirname($to));
    }
}

/** Write the tiles and the preview of one photo in the work folder, then move them to the output. */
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

    // Older output of this photo can exist: of a file that changed, or of a run that stopped.
    removeOutput($output);
    move($work . '/photo_files', $output . '_files');
    move($work . '/photo_preview.jpg', $output . '_preview.jpg');
    move($work . '/photo.dzi', $output . '.dzi');
}

/**
 * The output paths (with no extension) below a folder of the target. A tile folder counts as one
 * output, and the search does not go into it, because it holds most of the files.
 *
 * @return array<string, true>
 */
function outputs(string $folder): array
{
    $found = [];
    foreach (scandir($folder) as $name) {
        $path = $folder . '/' . $name;
        if ($name === '.' || $name === '..') {
            continue;
        }
        if (is_dir($path) && ! is_link($path)) {
            if (str_ends_with($name, '_files')) {
                $found[substr($path, 0, -strlen('_files'))] = true;
            } else {
                $found += outputs($path);
            }

            continue;
        }
        foreach (['.dzi', '.failed', '_preview.jpg'] as $suffix) {
            if (str_ends_with($name, $suffix)) {
                $found[substr($path, 0, -strlen($suffix))] = true;
            }
        }
    }

    return $found;
}

/**
 * Remove the output of each photo that is not in the source folder now, and each folder that then
 * has no content.
 *
 * @param  array<string, string>  $photos
 */
function removeOrphans(string $target, array $photos): int
{
    $removed = 0;
    foreach (array_keys(outputs($target)) as $output) {
        if (isset($photos[substr($output, strlen($target) + 1)])) {
            continue;
        }
        removeOutput($output);
        if (is_file($output . '.failed')) {
            unlink($output . '.failed');
        }
        $removed++;
        for ($folder = dirname($output); $folder !== $target && count(scandir($folder)) === 2; $folder = dirname($folder)) {
            rmdir($folder);
        }
    }

    return $removed;
}

/** Write a file in one step, and only when its content changes. */
function publish(string $file, string $content, string $work): void
{
    if (is_file($file) && file_get_contents($file) === $content) {
        return;
    }
    if (! is_dir($work)) {
        mkdir($work, 0755, true);
    }
    file_put_contents($work . '/publish', $content);
    move($work . '/publish', $file);
}

function setting(string $name, ?int $default = null): string
{
    $value = getenv($name);
    if ($value === false || $value === '') {
        if ($default === null) {
            fwrite(STDERR, "Set TILER_SOURCE, TILER_TARGET and TILER_WORK.\n");
            exit(2);
        }

        return (string) $default;
    }

    return rtrim($value, '/');
}

$source = setting('TILER_SOURCE');
$target = setting('TILER_TARGET');
$work = setting('TILER_WORK');
$settle = (int) setting('TILER_SETTLE_SECONDS', SETTLE_SECONDS);
$retry = (int) setting('TILER_RETRY_SECONDS', RETRY_SECONDS);

if (! is_dir($source)) {
    echo "There are no uploads: $source does not exist.\n";
    exit(0);
}
if (! is_dir($target)) {
    mkdir($target, 0755, true);
}

$photos = photos($source);
$sizes = sizeList($target . '/sizes.json');
$now = time();
$tiled = 0;
$failed = 0;
$waiting = 0;
foreach ($photos as $relative => $path) {
    $output = $target . '/' . $relative;
    $marker = $output . '.failed';
    $changed = filemtime($path);
    if (is_file($output . '.dzi') && filemtime($output . '.dzi') >= $changed) {
        // The tiles are current. A run before the size list made them, so their descriptor answers.
        $sizes[$relative] = $sizes[$relative] ?? descriptorSize($output . '.dzi');

        continue;
    }
    if ($now - $changed < $settle || (is_file($marker) && $now - filemtime($marker) < $retry)) {
        // The photo waits. The tiles of an earlier run keep their entry in the list, but a marker says
        // that the last run on the photo failed, and then the descriptor of the old tiles gives no size.
        if (! is_file($marker)) {
            $sizes[$relative] = $sizes[$relative] ?? descriptorSize($output . '.dzi');
        }
        $waiting++;

        continue;
    }
    if (! is_dir(dirname($output))) {
        mkdir(dirname($output), 0755, true);
    }
    // The marker is there while the work runs. If the process stops, for example at the memory
    // limit, the marker stays, and the next runs go on to the other photos.
    file_put_contents($marker, MARKER_TEXT);
    try {
        $image = load($path);
        tile($image, $path, $work, $output);
    } catch (Exception $error) {
        // The file is damaged, or the volume is full. The other photos must get their tiles.
        // A photo with no tiles has no size, so the page gives its tile the ratio 3:2.
        unset($sizes[$relative]);
        fwrite(STDERR, "no tiles for $relative: " . strtok(trim($error->getMessage()), "\n") . "\n");
        $failed++;

        continue;
    }
    // The image is upright, so its size is the size that the descriptor of the photo records.
    $sizes[$relative] = ['width' => (int) $image->get('width'), 'height' => (int) $image->get('height')];
    unlink($marker);
    echo "tiled $relative\n";
    $tiled++;
}
removeTree($work);
$removed = removeOrphans($target, $photos);
// The list follows the photos: the entry of a photo that failed or that the source folder no longer
// holds goes, and the entry of each other photo stays.
$sizes = array_filter(array_intersect_key($sizes, $photos), 'is_array');
ksort($sizes);
publish($target . '/accounts.json', json_encode(['accounts' => accounts($source)]) . "\n", $work);
publish($target . '/sizes.json', json_encode((object) $sizes, JSON_UNESCAPED_SLASHES) . "\n", $work);
removeTree($work);

printf("tiled %d, failed %d, waiting %d, removed %d, photos %d\n", $tiled, $failed, $waiting, $removed, count($photos));
exit($failed > 0 ? 1 : 0);
