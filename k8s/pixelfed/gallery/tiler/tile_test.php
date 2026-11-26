<?php

// Test of tile.php. It runs in the Pixelfed image, which has PHP and libvips: make test-gallery-tiler
// It makes photos in a temporary folder, runs tile.php as the CronJob does, and reads the result.

declare(strict_types=1);

require '/var/www/vendor/autoload.php';

use Jcupitt\Vips;

$failures = 0;

function check(bool $ok, string $what): void
{
    global $failures;
    if (! $ok) {
        $failures++;
    }
    echo ($ok ? 'ok   ' : 'FAIL ') . $what . "\n";
}

/** Run tile.php with the two folders and return its exit code and its output. */
function tile(string $source, string $target): array
{
    $command = sprintf(
        'TILER_SOURCE=%s TILER_TARGET=%s php %s 2>&1',
        escapeshellarg($source),
        escapeshellarg($target),
        escapeshellarg(__DIR__ . '/tile.php')
    );
    exec($command, $output, $code);

    return [$code, implode("\n", $output)];
}

/** The width and height that a Deep Zoom descriptor gives. */
function dziSize(string $file): array
{
    $xml = simplexml_load_file($file);

    return [(int) $xml->Size['Width'], (int) $xml->Size['Height']];
}

/** A photo with a color ramp, so that each tile has content. */
function ramp(int $width, int $height): Vips\Image
{
    $xyz = Vips\Image::xyz($width, $height);
    $red = $xyz->extract_band(0)->multiply(255 / $width);
    $green = $xyz->extract_band(1)->multiply(255 / $height);

    return $red->bandjoin([$green, $red->multiply(0)->add(96)])
        ->cast('uchar')
        ->copy(['interpretation' => 'srgb']);
}

$work = sys_get_temp_dir() . '/tile-test-' . bin2hex(random_bytes(4));
$source = $work . '/m';
$target = $work . '/tiles';
$folder = '_v2/1/ab/cd';
mkdir($source . '/' . $folder, 0755, true);

// A photo of 3000 x 2000, and the thumbnail that Pixelfed stores beside it.
ramp(3000, 2000)->writeToFile("$source/$folder/photo.jpg", ['Q' => 90]);
ramp(640, 640)->writeToFile("$source/$folder/photo_thumb.jpg", ['Q' => 90]);
// A photo that the camera stored on its side: the EXIF orientation 6 turns it by 90 degrees.
$side = ramp(3000, 2000)->copy();
$side->set('orientation', 6);
$side->writeToFile("$source/$folder/side.jpg", ['Q' => 90]);
// A photo with a Display P3 profile. In sRGB, its red value is higher than 200.
Vips\Image::black(1200, 800)->add([200, 60, 60])->cast('uchar')->copy(['interpretation' => 'srgb'])
    ->writeToFile("$source/$folder/wide.jpg", ['Q' => 95, 'profile' => 'p3']);
// A PNG with an alpha band.
ramp(1000, 700)->bandjoin(128)->writeToFile("$source/$folder/alpha.png");
// A file that is not a photo, a file that no loader can read, and a video.
file_put_contents("$source/$folder/broken.jpg", 'this is not a JPEG file');
file_put_contents("$source/$folder/clip.mp4", 'video');

// First run.
[$code, $output] = tile($source, $target);
check($code === 0, "the first run ends with exit 0: $output");
check(is_file("$target/$folder/photo.dzi"), 'photo.dzi exists');
check(is_file("$target/$folder/photo.dzi") && dziSize("$target/$folder/photo.dzi") === [3000, 2000], 'photo.dzi gives 3000 x 2000');
check(is_file("$target/$folder/photo_files/12/0_0.jpg"), 'the level of the full size (12) has its first tile');
check(count(glob("$target/$folder/photo_files/12/*.jpg")) === 24, 'the full size has 6 x 4 tiles of 510 pixels');
check(! is_file("$target/$folder/photo_files/vips-properties.xml"), 'no properties file with the metadata of the photo');
check(is_file("$target/$folder/photo_preview.jpg"), 'photo_preview.jpg exists');
$preview = is_file("$target/$folder/photo_preview.jpg") ? getimagesize("$target/$folder/photo_preview.jpg") : [0, 0];
check($preview[0] === 720 && $preview[1] === 480, "the preview is 720 x 480 (it is {$preview[0]} x {$preview[1]})");
check(! is_file("$target/$folder/photo_thumb.dzi"), 'the thumbnail of Pixelfed gets no tiles');
check(! is_file("$target/$folder/clip.dzi"), 'a video gets no tiles');
check(is_file("$target/$folder/side.dzi") && dziSize("$target/$folder/side.dzi") === [2000, 3000], 'a photo on its side is turned: 2000 x 3000');
$sidePreview = is_file("$target/$folder/side_preview.jpg") ? getimagesize("$target/$folder/side_preview.jpg") : [0, 0];
check($sidePreview[0] === 320 && $sidePreview[1] === 480, "the preview of the photo on its side is 320 x 480 (it is {$sidePreview[0]} x {$sidePreview[1]})");
if (is_file("$target/$folder/wide_files/11/0_0.jpg")) {
    $tile = Vips\Image::newFromFile("$target/$folder/wide_files/11/0_0.jpg");
    $redValue = $tile->extract_band(0)->avg();
    check($redValue > 206, "a Display P3 photo is converted to sRGB (red is $redValue)");
    check($tile->typeOf('icc-profile-data') === 0 && $tile->typeOf('exif-data') === 0, 'a tile holds no profile and no EXIF data');
    $widePreview = Vips\Image::newFromFile("$target/$folder/wide_preview.jpg");
    $redValue = $widePreview->extract_band(0)->avg();
    check($redValue > 206, "the preview of a Display P3 photo is converted to sRGB (red is $redValue)");
} else {
    check(false, 'the Display P3 photo has tiles');
}
check(is_file("$target/$folder/alpha.dzi"), 'a PNG with an alpha band gets tiles');
check(! is_file("$target/$folder/broken.dzi") && is_file("$target/$folder/broken.failed"), 'a file that no loader can read gets a marker and no tiles');
check(! is_dir("$target/.part"), 'the work folder does not stay');

// Second run: nothing new.
$before = filemtime("$target/$folder/photo.dzi");
clearstatcache();
sleep(1);
[$code, $output] = tile($source, $target);
clearstatcache();
check($code === 0 && filemtime("$target/$folder/photo.dzi") === $before, 'the second run makes no tiles again');
check(str_contains($output, 'tiled 0'), "the second run reports 0 new photos: $output");

// The owner deletes a post: its tiles go.
unlink("$source/$folder/photo.jpg");
unlink("$source/$folder/broken.jpg");
[$code, $output] = tile($source, $target);
check($code === 0, 'the run after a delete ends with exit 0');
check(! is_file("$target/$folder/photo.dzi") && ! is_dir("$target/$folder/photo_files") && ! is_file("$target/$folder/photo_preview.jpg"), 'the tiles of a deleted photo are removed');
check(! is_file("$target/$folder/broken.failed"), 'the marker of a deleted file is removed');
check(is_file("$target/$folder/side.dzi") && is_dir("$target/$folder/side_files"), 'the tiles of the other photos stay');

// No uploads yet: the source folder does not exist.
[$code, $output] = tile($work . '/none', $work . '/tiles-none');
check($code === 0, 'a missing source folder is not an error');

exec('rm -r ' . escapeshellarg($work));
echo $failures === 0 ? "PASS\n" : "FAILED: $failures\n";
exit($failures === 0 ? 0 : 1);
