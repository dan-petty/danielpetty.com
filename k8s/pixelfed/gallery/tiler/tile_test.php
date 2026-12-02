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

/**
 * Run tile.php and return its exit code and its output. A photo is ready for the tiler at once
 * (TILER_SETTLE_SECONDS=0), unless $settings changes that.
 *
 * @param  array<string, string>  $settings
 */
function tile(string $root, array $settings = []): array
{
    $settings += [
        'TILER_SOURCE' => $root . '/m',
        'TILER_TARGET' => $root . '/public/tiles',
        'TILER_WORK' => $root . '/work',
        'TILER_SETTLE_SECONDS' => '0',
    ];
    $command = '';
    foreach ($settings as $name => $value) {
        $command .= $name . '=' . escapeshellarg($value) . ' ';
    }
    exec($command . 'php ' . escapeshellarg(__DIR__ . '/tile.php') . ' 2>&1', $output, $code);

    return [$code, implode("\n", $output)];
}

/** The width and height that a Deep Zoom descriptor gives. */
function dziSize(string $file): array
{
    if (! is_file($file)) {
        return [0, 0];
    }
    $xml = simplexml_load_file($file);

    return [(int) $xml->Size['Width'], (int) $xml->Size['Height']];
}

/** The width and height of an image file, or 0 x 0 when it does not exist. */
function imageSize(string $file): string
{
    $size = is_file($file) ? getimagesize($file) : [0, 0];

    return $size[0] . ' x ' . $size[1];
}

/** The size list that the tiler writes, or an empty list when the file does not exist. */
function sizeList(string $file): array
{
    $sizes = json_decode((string) @file_get_contents($file), true);

    return is_array($sizes) ? $sizes : [];
}

/** One entry of the size list as "3000 x 2000", and "0 x 0" when the list has no entry. */
function listedSize(array $sizes, string $relative): string
{
    $size = is_array($sizes[$relative] ?? null) ? $sizes[$relative] : [];

    return ($size['width'] ?? 0) . ' x ' . ($size['height'] ?? 0);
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

$root = sys_get_temp_dir() . '/tile-test-' . bin2hex(random_bytes(4));
$source = $root . '/m';
$target = $root . '/public/tiles';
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
// A PNG with an alpha band, a file name in upper case, and a photo with no folder.
ramp(1000, 700)->bandjoin(128)->writeToFile("$source/$folder/alpha.png");
ramp(900, 600)->writeToFile("$source/$folder/UPPER.JPG", ['Q' => 90]);
ramp(900, 600)->writeToFile("$source/top.jpg", ['Q' => 90]);
// A photo of a second account.
mkdir("$source/_v2/2/ef/gh", 0755, true);
ramp(900, 600)->writeToFile("$source/_v2/2/ef/gh/solo.jpg", ['Q' => 90]);
// A WebP with a good header and damaged pixel data. Its name puts it before each other photo.
ramp(800, 600)->writeToFile("$source/$folder/aaa-damaged.webp", ['Q' => 80]);
$bytes = file_get_contents("$source/$folder/aaa-damaged.webp");
$middle = intdiv(strlen($bytes), 2);
file_put_contents("$source/$folder/aaa-damaged.webp", substr($bytes, 0, $middle) . str_repeat("\xAB", 64) . substr($bytes, $middle + 64));
// A file that is not a photo, and a video.
file_put_contents("$source/$folder/broken.jpg", 'this is not a JPEG file');
file_put_contents("$source/$folder/clip.mp4", 'video');
// What a run that stopped can leave: tiles with no descriptor, of a photo that exists and of one that does not.
mkdir("$target/$folder/photo_files/12", 0755, true);
file_put_contents("$target/$folder/photo_files/12/stale.jpg", 'stale');
mkdir("$target/$folder/gone_files/12", 0755, true);
file_put_contents("$target/$folder/gone_files/12/0_0.jpg", 'stale');
file_put_contents("$target/$folder/gone_preview.jpg", 'stale');
mkdir("$root/work/photo_files", 0755, true);

// First run.
[$code, $output] = tile($root);
check($code === 1, "a run with a photo that fails ends with exit 1: $output");
check(dziSize("$target/$folder/photo.dzi") === [3000, 2000], 'photo.dzi gives 3000 x 2000');
check(is_file("$target/$folder/photo_files/12/0_0.jpg"), 'the level of the full size (12) has its first tile');
check(count(glob("$target/$folder/photo_files/12/*.jpg")) === 24, 'the full size has 6 x 4 tiles of 510 pixels, and no file of the stopped run');
check(! is_file("$target/$folder/photo_files/vips-properties.xml"), 'no properties file with the metadata of the photo');
check(imageSize("$target/$folder/photo_preview.jpg") === '720 x 480', 'the preview is 720 x 480: ' . imageSize("$target/$folder/photo_preview.jpg"));
check(! is_file("$target/$folder/photo_thumb.dzi") && ! is_file("$target/$folder/photo_thumb.failed"), 'the thumbnail of Pixelfed gets no tiles');
check(! is_file("$target/$folder/clip.dzi") && ! is_file("$target/$folder/clip.failed"), 'the tiler does not read a video');
check(dziSize("$target/$folder/side.dzi") === [2000, 3000], 'a photo on its side is turned: 2000 x 3000');
check(imageSize("$target/$folder/side_preview.jpg") === '320 x 480', 'the preview of the photo on its side is 320 x 480: ' . imageSize("$target/$folder/side_preview.jpg"));
if (is_file("$target/$folder/wide_files/11/0_0.jpg")) {
    $tile = Vips\Image::newFromFile("$target/$folder/wide_files/11/0_0.jpg");
    $redValue = $tile->extract_band(0)->avg();
    check($redValue > 206, "a Display P3 photo is converted to sRGB (red is $redValue)");
    check($tile->typeOf('icc-profile-data') === 0 && $tile->typeOf('exif-data') === 0, 'a tile holds no profile and no EXIF data');
    $redValue = Vips\Image::newFromFile("$target/$folder/wide_preview.jpg")->extract_band(0)->avg();
    check($redValue > 206, "the preview of a Display P3 photo is converted to sRGB (red is $redValue)");
} else {
    check(false, 'the Display P3 photo has tiles');
}
check(is_file("$target/$folder/alpha.dzi"), 'a PNG with an alpha band gets tiles');
check(is_file("$target/$folder/UPPER.dzi"), 'a file name in upper case gets tiles');
check(is_file("$target/top.dzi"), 'a photo with no folder gets tiles');
check(! is_file("$target/$folder/aaa-damaged.dzi") && ! is_dir("$target/$folder/aaa-damaged_files"), 'a photo with damaged pixel data gets no tiles');
check(is_file("$target/$folder/aaa-damaged.failed") && is_file("$target/$folder/broken.failed"), 'each file that fails gets a marker');
check(! str_contains((string) @file_get_contents("$target/$folder/broken.failed"), $root), 'a marker does not show a path of the server');
check(str_contains($output, 'aaa-damaged') && str_contains($output, 'broken'), 'the output names each file that fails');
check(! is_dir("$target/$folder/gone_files") && ! is_file("$target/$folder/gone_preview.jpg"), 'tiles with no descriptor and no photo are removed');
check(! is_dir("$root/work") || count(scandir("$root/work")) === 2, 'the work folder is empty after the run');
check(count(glob("$target/.[!.]*")) === 0, 'the work is not below the folder that the web server shows');
check(json_decode((string) @file_get_contents("$target/accounts.json"), true) === ['accounts' => ['1', '2']], 'accounts.json lists the accounts that have files: ' . @file_get_contents("$target/accounts.json"));

// The size list gives each tiled photo the size of its descriptor, and no entry to a failure.
$first = sizeList("$target/sizes.json");
$listed = true;
foreach (["$folder/photo", "$folder/side", "$folder/alpha", "$folder/UPPER", 'top', '_v2/2/ef/gh/solo'] as $relative) {
    $listed = $listed && array_key_exists($relative, $first);
}
check($listed, 'each photo that gets tiles is in the size list: ' . json_encode($first));
check(listedSize($first, "$folder/photo") === '3000 x 2000', 'the size of the photo is 3000 x 2000: ' . listedSize($first, "$folder/photo"));
check(listedSize($first, "$folder/side") === '2000 x 3000', 'the size of the photo on its side is 2000 x 3000: ' . listedSize($first, "$folder/side"));
check(listedSize($first, "$folder/alpha") === '1000 x 700' && listedSize($first, 'top') === '900 x 600' && listedSize($first, '_v2/2/ef/gh/solo') === '900 x 600', 'each other photo has its size: ' . json_encode($first));
$agree = true;
foreach (array_keys($first) as $relative) {
    $agree = $agree && listedSize($first, $relative) === implode(' x ', dziSize("$target/$relative.dzi"));
}
check($agree, 'each entry of sizes.json has the size of the descriptor of its photo');
check(! array_key_exists("$folder/aaa-damaged", $first), 'a photo with damaged pixel data has no size entry');
check(! array_key_exists("$folder/broken", $first), 'a file that is not a photo has no size entry');
check(! array_key_exists("$folder/photo_thumb", $first) && ! array_key_exists("$folder/clip", $first), 'the thumbnail of Pixelfed and the video have no size entry');

// Second run: nothing new, and no new try for a file that failed.
$before = filemtime("$target/$folder/photo.dzi");
sleep(1);
[$code, $output] = tile($root);
clearstatcache();
check($code === 0, "a run with no new failure ends with exit 0: $output");
check(filemtime("$target/$folder/photo.dzi") === $before && str_contains($output, 'tiled 0'), 'the second run makes no tiles again');
$sizes = sizeList("$target/sizes.json");
check($sizes === $first, 'the size list keeps each entry when the run tiles nothing: ' . json_encode($sizes));

// A tiles folder of a run before the size list has no sizes.json: the descriptors give the sizes.
unlink("$target/sizes.json");
[$code, $output] = tile($root);
$sizes = sizeList("$target/sizes.json");
check($code === 0 && $sizes === $first, 'a run with no size list reads the descriptors: ' . json_encode($sizes));

// After the wait time, the tiler tries a file that failed again.
[$code, $output] = tile($root, ['TILER_RETRY_SECONDS' => '0']);
check($code === 1 && str_contains($output, 'aaa-damaged'), 'after the wait time, the tiler tries a file that failed again');

// A new file can be in work in Pixelfed. The tiler waits until the file is some minutes old.
ramp(900, 600)->writeToFile("$source/$folder/fresh.jpg", ['Q' => 90]);
[$code, $output] = tile($root, ['TILER_SETTLE_SECONDS' => '3600']);
check(! is_file("$target/$folder/fresh.dzi") && ! is_file("$target/$folder/fresh.failed"), 'a file that is too new waits');
[$code, $output] = tile($root);
check(is_file("$target/$folder/fresh.dzi"), 'the file gets tiles when it is old enough');
check(listedSize(sizeList("$target/sizes.json"), "$folder/fresh") === '900 x 600', 'the new file is in the size list');

// A photo that had tiles and then fails leaves the size list.
touch("$target/$folder/fresh.dzi", time() - 100);
file_put_contents("$source/$folder/fresh.jpg", 'this is not a JPEG file');
clearstatcache();
[$code, $output] = tile($root);
check($code === 1 && ! array_key_exists("$folder/fresh", sizeList("$target/sizes.json")), 'a photo that fails after its tiles has no size entry: ' . json_encode(sizeList("$target/sizes.json")));

// A file that changed after its tiles gets new tiles.
touch("$target/$folder/side.dzi", time() - 100);
ramp(1000, 500)->writeToFile("$source/$folder/side.jpg", ['Q' => 90]);
clearstatcache();
[$code, $output] = tile($root);
check(dziSize("$target/$folder/side.dzi") === [1000, 500], 'a changed file gets new tiles: ' . implode(' x ', dziSize("$target/$folder/side.dzi")));
check(imageSize("$target/$folder/side_preview.jpg") === '960 x 480', 'a changed file gets a new preview: ' . imageSize("$target/$folder/side_preview.jpg"));

// The owner deletes posts: their tiles and markers go, and a folder with no content goes.
unlink("$source/$folder/photo.jpg");
unlink("$source/$folder/broken.jpg");
unlink("$source/_v2/2/ef/gh/solo.jpg");
[$code, $output] = tile($root);
check($code === 0, "the run after a delete ends with exit 0: $output");
check(! is_file("$target/$folder/photo.dzi") && ! is_dir("$target/$folder/photo_files") && ! is_file("$target/$folder/photo_preview.jpg"), 'the tiles of a deleted photo are removed');
check(! is_file("$target/$folder/broken.failed"), 'the marker of a deleted file is removed');
check(! is_dir("$target/_v2/2"), 'a folder with no content is removed');
check(is_file("$target/$folder/side.dzi") && is_dir("$target/$folder/side_files"), 'the output of the other photos stays');
check(json_decode((string) @file_get_contents("$target/accounts.json"), true) === ['accounts' => ['1']], 'an account with no file is not in accounts.json: ' . @file_get_contents("$target/accounts.json"));

// The size list follows the photos: the entry of a deleted photo goes, and the others stay.
$sizes = sizeList("$target/sizes.json");
$expected = $first;
unset($expected["$folder/photo"], $expected['_v2/2/ef/gh/solo']);
$expected["$folder/side"] = ['width' => 1000, 'height' => 500];
ksort($expected);
check(! array_key_exists("$folder/photo", $sizes), 'the size entry of a deleted photo is removed');
check(! array_key_exists('_v2/2/ef/gh/solo', $sizes), 'the size entry of a photo of a deleted account is removed');
check(! array_key_exists("$folder/fresh", $sizes), 'the size entry of a photo that failed is not in the list');
check($sizes === $expected, 'the size entry of each photo that remains stays: ' . json_encode($sizes));

// No uploads yet: the source folder does not exist.
[$code, $output] = tile($root, ['TILER_SOURCE' => $root . '/none', 'TILER_TARGET' => $root . '/public/tiles-none']);
check($code === 0, 'a missing source folder is not an error');

// The three folders are necessary.
[$code, $output] = tile($root, ['TILER_WORK' => '']);
check($code === 2, 'a missing setting ends with exit 2');

exec('rm -r ' . escapeshellarg($root));
echo $failures === 0 ? "PASS\n" : "FAILED: $failures\n";
exit($failures === 0 ? 0 : 1);
