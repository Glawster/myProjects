<?php

// PSR-12 uses four spaces. Risky fixers stay off. The migration set is filled
// from the PHP that runs the fixer, not from a consumer pin.
// A bulk format belongs in its own commit. Record that commit in the
// project-owned file .git-blame-ignore-revs.

$finder = (new PhpCsFixer\Finder())
    ->in(__DIR__)
    ->exclude([
        'vendor',
        'node_modules',
        'cache',
        '.cache',
        'generated',
        'test-results',
        '.phpunit.cache',
    ])
    ->name('*.php');

return (new PhpCsFixer\Config())
    ->setRiskyAllowed(false)
    ->setRules([
        '@PSR12' => true,
        '@PHP_TARGET_MIGRATION@' => true,
        'array_syntax' => ['syntax' => 'short'],
        'no_unused_imports' => true,
        'ordered_imports' => ['sort_algorithm' => 'alpha'],
        'single_quote' => true,
        'trailing_comma_in_multiline' => true,
    ])
    ->setFinder($finder);
