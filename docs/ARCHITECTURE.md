# Architecture Guide

## System Components

```mermaid
graph TD
    CLI[CLI Module] --> Scan[Repository Scanner]
    CLI --> AST[AST Parser]
    CLI --> Dependency[Dependency Analyzer]
    CLI --> Graph[Call Graph Builder]
    
    Scan --> Index[Repository Index]
    AST --> Index
    Dependency --> Index
    Graph --> Index
    
    Index --> Rules[Rule Engine]
    Rules --> Compliance[Compliance Evaluator]
    Compliance --> Gaps[Gap Detector]
    Gaps --> Planning[Patch Planner]
    Planning --> Patch[Patch Generator]
    Patch --> Validation[Validation Engine]
    Validation --> Report[Report Generator]
    Report --> Dashboard[Coverage Dashboard]
```

## Performance & Scalability Architecture
- **PerformanceOptimizer**: Multi-core process executor for parsing, threads executor for file scanning.
- **IncrementalExecutionEngine**: Caches AST and matches rule versions to re-evaluate only modified files.
- **MemoryOptimizer**: Streams file generators and evicts cache items to control footprint.
