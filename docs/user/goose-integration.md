# Goose Integration Guide

Sugar supports [Goose](https://github.com/block/goose) as an alternative AI backend executor to Claude Code. This guide explains how to configure and use Goose with Sugar for autonomous development.

## Overview

Goose is an open-source AI agent from Block that provides:

- **Multi-provider support**: OpenAI, Anthropic, OpenRouter, and more
- **Extensible architecture**: MCP server integration, custom extensions
- **Profile system**: Different configurations for different use cases
- **Session management**: Resume previous conversations

Sugar integrates with Goose as a backend executor, allowing you to use your preferred AI agent while maintaining all of Sugar's workflow automation, task management, and quality gates.

## Prerequisites

1. **Install Goose**: Follow the [Goose installation guide](https://github.com/block/goose#installation)

```bash
# Using pipx (recommended)
pipx install goose-ai

# Or using pip
pip install goose-ai
```

2. **Configure Goose**: Set up your preferred AI provider

```bash
# Configure with interactive setup
goose configure
```

3. **Verify Installation**:

```bash
goose --version
```

## Configuration

### Enabling Goose as Backend

Edit your `.sugar/config.yaml` to use Goose:

```yaml
sugar:
  # Set the backend to Goose
  executor:
    backend: "goose"  # Options: "claude" | "goose" | "auto"
  
  # Goose-specific configuration
  goose:
    command: "goose"              # Path to Goose CLI
    timeout: 1800                 # 30 minutes max per task
    profile: "default"            # Goose profile to use
    provider: "openai"            # AI provider
    model: "gpt-4o"               # Model to use
    session_name: "sugar-session" # Session name for continuity
    resume_session: true          # Resume previous sessions
```

### Backend Options

| Backend | Description |
|---------|-------------|
| `claude` | Use Claude Code CLI (default) |
| `goose` | Use Goose AI agent |
| `auto` | Try Claude first, fall back to Goose |

### Provider Configuration

Goose supports multiple AI providers. Configure your preferred one:

```yaml
goose:
  # OpenAI (default)
  provider: "openai"
  model: "gpt-4o"
  
  # Or Anthropic
  # provider: "anthropic"
  # model: "claude-3-sonnet"
  
  # Or OpenRouter
  # provider: "openrouter"
  # model: "openai/gpt-4-turbo"
```

### Profile Configuration

Use Goose profiles for specialized behaviors:

```yaml
goose:
  profile: "default"        # Standard development tasks
  # profile: "coding"       # Code-focused profile
  # profile: "analysis"     # Code analysis profile
```

## Usage

### Basic Workflow

Once configured, use Sugar as normal. Goose will execute tasks automatically:

```bash
# Add tasks
sugar add "Implement user authentication" --type feature

# Run autonomous mode
sugar run

# Or single cycle
sugar run --once
```

### Dry Run Mode

Test your configuration without making actual changes:

```yaml
sugar:
  dry_run: true
```

Or via CLI:

```bash
sugar run --once --dry-run
```

### Checking Executor Status

Verify which executor is being used:

```bash
sugar status
```

Look for output like:

```
🦢 Using Goose AI agent executor
   Provider: openai, Model: gpt-4o
```

## Auto-Detection Mode

Use `backend: "auto"` to automatically select the best available executor:

```yaml
sugar:
  executor:
    backend: "auto"
```

With auto mode:
1. Sugar first tries to validate Claude Code CLI
2. If Claude is unavailable, it falls back to Goose
3. Clear log messages indicate which executor is active

## Troubleshooting

### Goose Not Found

If you see "Goose CLI not found":

1. Verify Goose is installed: `goose --version`
2. Check the command path in config:

```yaml
goose:
  command: "/full/path/to/goose"
```

3. Ensure Goose is in your PATH

### Provider Authentication

If tasks fail with authentication errors:

1. Configure your provider credentials:

```bash
# For OpenAI
export OPENAI_API_KEY="your-key"

# For Anthropic
export ANTHROPIC_API_KEY="your-key"
```

2. Or use Goose's configuration:

```bash
goose configure
```

### Timeout Issues

For long-running tasks, increase the timeout:

```yaml
goose:
  timeout: 3600  # 1 hour
```

### Session Issues

If session resumption causes problems:

```yaml
goose:
  resume_session: false
```

## Best Practices

### 1. Profile Selection

Create specialized Goose profiles for different task types:

```bash
# Create a coding-focused profile
goose configure --profile coding
```

Then reference it in Sugar:

```yaml
goose:
  profile: "coding"
```

### 2. Model Selection

Choose models based on task complexity:

| Task Type | Recommended Model |
|-----------|-------------------|
| Bug fixes | `gpt-4o` or `claude-3-sonnet` |
| Features | `gpt-4o` or `claude-3-opus` |
| Documentation | `gpt-4o-mini` or `claude-3-haiku` |

### 3. Cost Optimization

For cost-sensitive workloads:

```yaml
goose:
  provider: "openai"
  model: "gpt-4o-mini"  # Cheaper model for simpler tasks
```

### 4. Monitoring

Enable debug logging to monitor Goose execution:

```yaml
sugar:
  logging:
    level: "DEBUG"
```

## Comparison: Claude vs Goose

| Feature | Claude Code | Goose |
|---------|-------------|-------|
| Provider | Anthropic only | Multi-provider |
| Model Options | Claude models | Any supported model |
| Session Continuity | Built-in | Via profiles |
| Quality Gates | Full support | Full support |
| MCP Integration | Native | Native |

## Migration from Claude

To migrate from Claude Code to Goose:

1. Update your config:

```yaml
sugar:
  executor:
    backend: "goose"
```

2. Ensure Goose is configured with your preferred provider

3. Test with dry run:

```bash
sugar run --once --dry-run
```

4. Verify task execution works correctly

5. Remove `dry_run: true` to enable real execution

## Related Documentation

- [Quick Start Guide](quick-start.md)
- [Configuration Best Practices](configuration-best-practices.md)
- [CLI Reference](cli-reference.md)
- [FAQ](faq.md)

