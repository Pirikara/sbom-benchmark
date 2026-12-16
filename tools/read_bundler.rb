# Read lock data only. Do not evaluate a Gemfile or activate any locked gems.
require 'bundler'
require 'json'

# Only platform contracts request line-level evidence. Use Bundler's own
# selection independently for each target, without installing any gem.
def platform_records(lock, text)
  matcher = if defined?(Bundler::MatchPlatform) && Bundler::MatchPlatform.respond_to?(:select_best_platform_match)
    Bundler::MatchPlatform
  else
    Bundler::GemHelpers
  end
  lines = text.lines.map(&:chomp)
  selectors = lock.specs.to_h do |spec|
    suffix = spec.platform.to_s == "ruby" ? "" : "-#{spec.platform}"
    row = "    #{spec.name} (#{spec.version}#{suffix})"
    raise "expected a unique spec line for #{spec.full_name}" unless lines.count(row) == 1
    [spec, "/lines/#{lines.index(row)}"]
  end
  groups = lock.specs.group_by(&:name)
  pairs = lock.platforms.flat_map do |platform|
    selected = groups.transform_values { |options| matcher.select_best_platform_match(options, platform) }
    selected.values.flatten.flat_map do |spec|
      spec.dependencies.flat_map do |dep|
        selected.fetch(dep.name, []).filter_map do |target|
          [selectors.fetch(spec), selectors.fetch(target)] if dep.requirement.satisfied_by?(target.version)
        end
      end
    end
  end
  { records: selectors.values, record_edges: pairs.uniq }
end

with_records = ARGV.delete("--records")
puts JSON.generate(ARGV.to_h do |path|
  text = File.read(path)
  lock = Bundler::LockfileParser.new(text)
  next [path, platform_records(lock, text)] if with_records
  coords = lock.specs.to_h { |spec| [spec, [spec.name, spec.version.to_s]] }
  edges = []
  lock.specs.each do |spec|
    spec.dependencies.each do |dep|
      lock.specs.each do |target|
        if dep.name == target.name && dep.requirement.satisfied_by?(target.version)
          edges << [coords.fetch(spec), coords.fetch(target)]
        end
      end
    end
  end
  [path, { packages: coords.values, edges: edges, direct: lock.dependencies.keys }]
end)
