<?php

// Write one marker line when --confirm or -y is set.
// Without either flag the target file is left unchanged. --yes is rejected.

$message = "--yes is obsolete. Use --confirm or -y to apply changes. "
    . "The default is a preview.\n";
$args = array_slice($argv, 1);
if (in_array('--yes', $args, true)) {
    fwrite(STDERR, $message);
    exit(2);
}

$confirm = false;
$target = null;
foreach ($args as $arg) {
    if ($arg === '--confirm' || $arg === '-y') {
        $confirm = true;
        continue;
    }
    if (str_starts_with($arg, '-')) {
        fwrite(STDERR, "Unknown argument: {$arg}\n");
        exit(2);
    }
    $target = $arg;
}

if ($target === null) {
    fwrite(STDERR, "Usage: mutate.php <file> [--confirm|-y]\n");
    exit(2);
}

if (!$confirm) {
    fwrite(STDERR, "preview: would write {$target}\n");
    exit(0);
}

file_put_contents($target, "applied\n");
