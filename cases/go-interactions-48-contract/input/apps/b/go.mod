module modules.example.invalid/benchmark-app-1

go 1.23.0

require (
 modules.example.invalid/benchmark-core v1.2.3 // indirect
 modules.example.invalid/benchmark-leaf v1.4.0 // indirect
)

replace modules.example.invalid/benchmark-core => modules.example.invalid/benchmark-fork v1.5.0

exclude modules.example.invalid/benchmark-core v1.0.0
