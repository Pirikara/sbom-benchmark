<?php
// Load only the trusted Composer distribution. Fixture files are data, never autoloaders.
use Composer\DependencyResolver\Pool;
use Composer\Json\JsonFile;
use Composer\Package\Loader\ArrayLoader;
use Composer\Package\PackageInterface;

Phar::loadPhar($argv[1], 'composer.phar');
require 'phar://composer.phar/vendor/autoload.php';

function targets(Pool $pool, array $links): array
{
    $names = [];
    foreach ($links as $link) {
        $matches = $pool->whatProvides($link->getTarget(), $link->getConstraint());
        if (count($matches) > 1) {
            throw new UnexpectedValueException("Ambiguous locked providers for $link");
        }
        // Platform requirements and unsatisfied pins have no matching locked package.
        if ($matches) {
            $names[] = $matches[0]->getName();
        }
    }
    return $names;
}

function origin(PackageInterface $package): ?array
{
    $dist = $package->getDistType();
    $source = $package->getSourceType();
    if ($source === 'git' && $dist === null) {
        return ['vcs', $package->getSourceUrl(), $package->getSourceReference()];
    }
    if ($source === null && $dist === 'zip') {
        return ['download_url', $package->getDistUrl(), null];
    }
    if ($source === null && ($dist === null || $dist === 'path')) {
        return null;
    }
    throw new UnexpectedValueException("Unsupported locked origin for " . $package->getName());
}

function readLock(string $path): array
{
    $loader = new ArrayLoader();
    $lock = (new JsonFile($path))->read();
    $packages = [];
    foreach (['packages', 'packages-dev'] as $section) {
        foreach ($lock[$section] as $index => $entry) {
            $packages["/$section/$index"] = $loader->load($entry);
        }
    }
    $pool = new Pool(array_values($packages));
    $records = [];
    foreach ($packages as $pointer => $package) {
        $records[$pointer] = [
            'name' => $package->getName(),
            'version' => $package->getPrettyVersion(),
            'origin' => origin($package),
            'requires' => targets($pool, $package->getRequires()),
        ];
    }

    $manifest = dirname($path) . '/composer.json';
    $roots = [];
    if (is_file($manifest)) {
        $root = (new JsonFile($manifest))->read();
        foreach (['require' => 'prod', 'require-dev' => 'dev'] as $section => $scope) {
            $links = $loader->parseLinks($root['name'] ?? '__root__', $root['version'] ?? '',
                                         $section, $root[$section] ?? []);
            $roots[$scope] = targets($pool, $links);
        }
    }
    return ['records' => (object) $records, 'roots' => (object) $roots];
}

$results = [];
foreach (array_slice($argv, 2) as $path) {
    $results[$path] = readLock($path);
}
echo json_encode($results, JSON_THROW_ON_ERROR);
