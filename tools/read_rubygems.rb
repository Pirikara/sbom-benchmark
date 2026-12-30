# Read built gem metadata and payload bytes in memory.
require 'base64'
require 'digest'
require 'json'
require 'rubygems/package'
require 'stringio'
require 'zlib'

def read_gem(bytes)
  package = Gem::Package.new(StringIO.new(bytes))
  spec = package.spec
  nested = []
  jars = []
  Gem::Package::TarReader.new(StringIO.new(bytes)) do |archive|
    archive.seek('data.tar.gz') do |data|
      Zlib::GzipReader.wrap(data) do |gzip|
        Gem::Package::TarReader.new(gzip) do |payload|
          payload.each do |member|
            next unless member.file?

            name = member.full_name
            if name.end_with?('.gem')
              nested << read_gem(member.read)
            elsif name.end_with?('.jar')
              jars << [name, Base64.strict_encode64(member.read)]
            end
          end
        end
      end
    end
  end
  {
    coordinate: [spec.name, spec.version.to_s],
    dependencies: spec.dependencies.map do |dep|
      requirement = dep.requirement.to_s
      [dep.name, dep.type, requirement == '>= 0' ? '' : requirement]
    end,
    exact_runtime_dependencies: spec.runtime_dependencies.filter_map do |dep|
      constraints = dep.requirement&.requirements
      next unless constraints&.one?

      operator, version = constraints.first
      [dep.name, version.to_s] if operator == '='
    end,
    requirements: spec.requirements,
    jars: jars,
    nested: nested,
    sha256: Digest::SHA256.hexdigest(bytes)
  }
end

puts JSON.generate(ARGV.to_h { |path| [path, read_gem(File.binread(path))] })
