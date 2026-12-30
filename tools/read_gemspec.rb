# Read the corpus's gemspec syntax without loading or evaluating a gemspec.
require 'json'
require 'ripper'
require 'rubygems'

def syntax_shape(node)
  return node unless node.is_a?(Array)
  return node.take(2) if node.first.to_s.start_with?('@')

  node.map { |child| syntax_shape(child) }
end

def statements(source)
  tree = Ripper.sexp(source)
  raise 'Invalid gemspec syntax' unless tree

  syntax_shape(tree.last)
end

SPECIFICATION_NEW = statements('Gem::Specification.new').first
TYPED_API = statements("Gem::Version.new(Gem::VERSION) >= Gem::Version.new('1.2.0')").first

def literal_string(node)
  case node
  in [:call, value, [:@period, '.'], [:@ident, 'freeze']]
    literal_string(value)
  in [:string_literal, [:string_content, [:@tstring_content, value]]]
    raise 'Escaped gemspec literals are outside this reader' if value.include?('\\')
    value
  else
    nil
  end
end

def typed_statements(body, receiver)
  # The assignment makes Ripper classify the receiver as a local variable.
  capability = statements("#{receiver} = nil; #{receiver}.respond_to? :specification_version").last
  body.flat_map do |statement|
    case statement
    in [:if, guard, current, _legacy] if guard == capability || guard == TYPED_API
      # The installed fixtures describe the typed API. Legacy branches are
      # alternative serializations of the declarations, not extra statements.
      typed_statements(current, receiver)
    else
      [statement]
    end
  end
end

def read_gemspec(path)
  case statements(File.read(path))
  in [[:method_add_block, SPECIFICATION_NEW,
       [:do_block, [:block_var, [:params, [[:@ident, receiver]], nil, nil, nil, nil, nil, nil], false],
        [:bodystmt, body, nil, nil, nil]]]]
    # Read only the specification body.
  else
    raise "#{path}: expected one Gem::Specification block"
  end

  identity = {}
  runtime = []
  typed_statements(body, receiver).each do |statement|
    case statement
    in [:assign, [:field, [:var_ref, [:@ident, ^receiver]], [:@period, '.'], [:@ident, field]], value]
      if %w[name version].include?(field)
        raise "#{path}: duplicate #{field} assignment" if identity.key?(field)
        identity[field] = literal_string(value)
      elsif !%w[authors summary specification_version].include?(field)
        raise "#{path}: unsupported gemspec field #{field}"
      end
    in [:method_add_arg, [:call, [:var_ref, [:@ident, ^receiver]], [:@period, '.'], [:@ident, method]],
        [:arg_paren, [:args_add_block, [name, *constraints], false]]]
      unless %w[add_runtime_dependency add_development_dependency add_dependency].include?(method)
        raise "#{path}: unsupported gemspec method #{method}"
      end
      name = literal_string(name)
      requirements = constraints.flat_map { |item| item.first == :array ? Array(item.last) : [item] }.map do |item|
        literal_string(item) or raise "#{path}: expected a literal requirement"
      end
      raise "#{path}: expected a literal dependency name" unless name
      requirement = Gem::Requirement.new(*requirements)
      runtime << [name, requirement] unless method == 'add_development_dependency'
    else
      raise "#{path}: unsupported gemspec statement"
    end
  end
  unless identity['name'] && identity.key?('version')
    raise "#{path}: expected name and version declarations"
  end

  [[identity['name'], identity['version']], runtime]
end

packages = ARGV.map { |path| read_gemspec(path) }
coordinates = packages.map(&:first)
edges = packages.flat_map do |source, dependencies|
  dependencies.flat_map do |name, requirement|
    coordinates.filter_map do |target|
      if target[0] == name && target[1] && requirement.satisfied_by?(Gem::Version.new(target[1]))
        [source, target]
      end
    end
  end
end
puts JSON.generate(coordinates: coordinates, edges: edges)
