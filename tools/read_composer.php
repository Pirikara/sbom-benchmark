<?php
// Load only the trusted Composer distribution. Fixture files are data, never autoloaders.
use Composer\DependencyResolver\Pool;
use Composer\Json\JsonFile;
use Composer\Package\Loader\ArrayLoader;
use Composer\Package\PackageInterface;
use Composer\Semver\Constraint\Constraint;

Phar::loadPhar($argv[1], 'composer.phar');
require 'phar://composer.phar/vendor/autoload.php';

function targets(Pool $pool, array $links): array
{
    $names = [];
    foreach ($links as $link) {
        $matches = $pool->whatProvides($link->getTarget(), $link->getConstraint());
        if (count($matches) > 1) {
            throw new UnexpectedValueException("Ambiguous package providers for $link");
        }
        // Platform requirements and unsatisfied pins have no matching package record.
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
    throw new UnexpectedValueException("Unsupported package origin for " . $package->getName());
}

function offeredExclusions(array $packages): ?array
{
    $locked = [];
    foreach ($packages as $package) {
        $locked[$package->getName()][$package->getVersion()] = true;
    }

    $exclusions = null;
    foreach ($packages as $package) {
        $offers = array_merge(array_values($package->getProvides()), array_values($package->getReplaces()));
        foreach ($offers as $link) {
            $constraint = $link->getConstraint();
            $pretty = $link->getPrettyConstraint();
            if ($pretty === 'self.version') {
                $pretty = $package->getPrettyVersion();
            }
            // Composer can normalize aliases and stability suffixes to equality too.
            if (!($constraint instanceof Constraint) || $constraint->getOperator() !== '==' ||
                !preg_match('/\A(?:==?[ \t]*)?v?([0-9]+\.[0-9]+\.[0-9]+)\z/', trim($pretty), $match)) {
                continue;
            }
            $exclusions ??= [];
            $name = $link->getTarget();
            if (!isset($locked[$name][$constraint->getVersion()])) {
                $exclusions[] = [$name, $match[1]];
            }
        }
    }
    return $exclusions;
}

function readPackageData(string $path): array
{
    $loader = new ArrayLoader();
    $document = (new JsonFile($path))->read();
    $installed = basename($path) === 'installed.json';
    $sections = $installed ? ['packages'] : ['packages', 'packages-dev'];
    $packages = [];
    foreach ($sections as $section) {
        if (!is_array($document[$section] ?? null)) {
            throw new UnexpectedValueException("Missing $section records in $path");
        }
        foreach ($document[$section] as $index => $entry) {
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
    if (!$installed && is_file($manifest)) {
        $root = (new JsonFile($manifest))->read();
        foreach (['require' => 'prod', 'require-dev' => 'dev'] as $section => $scope) {
            $links = $loader->parseLinks($root['name'] ?? '__root__', $root['version'] ?? '',
                                         $section, $root[$section] ?? []);
            $roots[$scope] = targets($pool, $links);
        }
    }
    return [
        'records' => (object) $records,
        'roots' => (object) $roots,
        'exclusions' => $installed ? null : offeredExclusions($packages),
    ];
}

$results = [];
foreach (array_slice($argv, 2) as $path) {
    $results[$path] = readPackageData($path);
}
echo json_encode($results, JSON_THROW_ON_ERROR);
