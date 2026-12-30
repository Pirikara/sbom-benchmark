# stub: bench-codec 1.3.0 ruby lib
Gem::Specification.new do |s|
  s.name = "bench-codec".freeze
  s.version = "1.3.0"
  if s.respond_to? :specification_version then
    s.specification_version = 4

    if Gem::Version.new(Gem::VERSION) >= Gem::Version.new('1.2.0') then
      s.add_development_dependency(%q<bench-reader>.freeze, [">= 1.0", "< 2"])
    else
      s.add_dependency(%q<bench-reader>.freeze, [">= 1.0", "< 2"])
    end
  else
    s.add_dependency(%q<bench-reader>.freeze, [">= 1.0", "< 2"])
  end
end
