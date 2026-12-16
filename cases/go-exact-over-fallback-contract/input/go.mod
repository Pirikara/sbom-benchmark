module modules.example.invalid/benchmark-app

go 1.22

require modules.example.invalid/benchmark-core v1.2.3

replace modules.example.invalid/benchmark-core => modules.example.invalid/benchmark-fallback v1.4.0
replace modules.example.invalid/benchmark-core v1.2.3 => modules.example.invalid/benchmark-exact v1.5.0
