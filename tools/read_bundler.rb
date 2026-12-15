# Read lock data only. Do not evaluate a Gemfile or activate any locked gems.
require 'bundler'
require 'json'

puts JSON.generate(ARGV.to_h do |path|
  lock = Bundler::LockfileParser.new(File.read(path))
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
