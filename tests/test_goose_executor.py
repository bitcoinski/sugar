"""
Tests for GooseWrapper Executor

Unit tests for the Goose AI agent executor implementation,
ensuring compatibility with Sugar's BaseExecutor interface.
"""

import pytest
import pytest_asyncio
import asyncio
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from sugar.executor.goose_wrapper import GooseWrapper
from sugar.executor.base import BaseExecutor


# ============================================================================
# Test Fixtures
# ============================================================================


@pytest.fixture
def goose_config():
    """Sample Goose configuration for testing"""
    return {
        "command": "goose",
        "timeout": 300,
        "profile": "default",
        "provider": "openai",
        "model": "gpt-4o",
        "dry_run": False,
        "session_name": "test-session",
        "resume_session": True,
    }


@pytest.fixture
def goose_config_dry_run():
    """Goose configuration with dry run enabled"""
    return {
        "command": "goose",
        "timeout": 300,
        "profile": "default",
        "provider": "anthropic",
        "model": "claude-3-sonnet",
        "dry_run": True,
        "session_name": "test-session",
    }


@pytest.fixture
def goose_wrapper(goose_config):
    """Create a GooseWrapper instance for testing"""
    return GooseWrapper(goose_config)


@pytest.fixture
def goose_wrapper_dry_run(goose_config_dry_run):
    """Create a GooseWrapper instance with dry run enabled"""
    return GooseWrapper(goose_config_dry_run)


@pytest.fixture
def sample_work_item():
    """Sample work item for testing"""
    return {
        "id": "goose-test-001",
        "type": "feature",
        "title": "Add user authentication",
        "description": "Implement user login and registration functionality",
        "priority": 4,
        "source": "manual",
        "context": {
            "component": "auth",
            "files": ["src/auth.py", "src/routes.py"],
        },
    }


@pytest.fixture
def sample_bug_fix_item():
    """Sample bug fix work item"""
    return {
        "id": "goose-test-002",
        "type": "bug_fix",
        "title": "Fix null pointer exception",
        "description": "Handle null values in user lookup function",
        "priority": 5,
        "source": "error_log",
        "context": {
            "file": "src/users.py",
            "line": 42,
            "error": "NullPointerException",
        },
    }


# ============================================================================
# Initialization Tests
# ============================================================================


class TestGooseWrapperInit:
    """Tests for GooseWrapper initialization"""

    def test_inherits_from_base_executor(self, goose_wrapper):
        """Verify GooseWrapper inherits from BaseExecutor"""
        assert isinstance(goose_wrapper, BaseExecutor)

    def test_default_configuration(self, goose_config):
        """Test default configuration values are set correctly"""
        wrapper = GooseWrapper(goose_config)

        assert wrapper.command == "goose"
        assert wrapper.timeout == 300
        assert wrapper.profile == "default"
        assert wrapper.provider == "openai"
        assert wrapper.model == "gpt-4o"
        assert wrapper.dry_run is False

    def test_custom_configuration(self):
        """Test custom configuration values are respected"""
        config = {
            "command": "/custom/path/goose",
            "timeout": 600,
            "profile": "coding-expert",
            "provider": "anthropic",
            "model": "claude-3-opus",
            "dry_run": True,
        }
        wrapper = GooseWrapper(config)

        assert wrapper.command == "/custom/path/goose"
        assert wrapper.timeout == 600
        assert wrapper.profile == "coding-expert"
        assert wrapper.provider == "anthropic"
        assert wrapper.model == "claude-3-opus"
        assert wrapper.dry_run is True

    def test_minimal_configuration(self):
        """Test wrapper works with minimal configuration"""
        wrapper = GooseWrapper({})

        assert wrapper.command == "goose"
        assert wrapper.timeout == 1800
        assert wrapper.profile == "default"
        assert wrapper.provider == "openai"
        assert wrapper.model == "gpt-4o"
        assert wrapper.dry_run is True  # Default is True for safety

    def test_get_executor_type(self, goose_wrapper):
        """Test executor type identification"""
        assert goose_wrapper.get_executor_type() == "goose_wrapper"


# ============================================================================
# Validation Tests
# ============================================================================


class TestGooseWrapperValidation:
    """Tests for Goose CLI validation"""

    @pytest.mark.asyncio
    async def test_validate_goose_available(self, goose_wrapper):
        """Test validation when Goose CLI is available"""
        mock_process = MagicMock()
        mock_process.returncode = 0
        mock_process.communicate = AsyncMock(
            return_value=(b"goose 1.0.0", b"")
        )

        with patch("asyncio.create_subprocess_exec", return_value=mock_process):
            result = await goose_wrapper.validate()
            assert result is True

    @pytest.mark.asyncio
    async def test_validate_goose_not_installed(self, goose_wrapper):
        """Test validation when Goose CLI is not installed"""
        with patch(
            "asyncio.create_subprocess_exec",
            side_effect=FileNotFoundError("goose not found"),
        ):
            result = await goose_wrapper.validate()
            assert result is False

    @pytest.mark.asyncio
    async def test_validate_goose_error(self, goose_wrapper):
        """Test validation when Goose CLI returns an error"""
        mock_process = MagicMock()
        mock_process.returncode = 1
        mock_process.communicate = AsyncMock(
            return_value=(b"", b"Error: invalid configuration")
        )

        with patch("asyncio.create_subprocess_exec", return_value=mock_process):
            result = await goose_wrapper.validate()
            assert result is False


# ============================================================================
# Dry Run Tests
# ============================================================================


class TestGooseWrapperDryRun:
    """Tests for dry run mode"""

    @pytest.mark.asyncio
    async def test_dry_run_returns_simulated_result(
        self, goose_wrapper_dry_run, sample_work_item
    ):
        """Test that dry run returns simulated results"""
        result = await goose_wrapper_dry_run.execute_work(sample_work_item)

        assert result["success"] is True
        assert result["simulated"] is True
        assert result["work_item_id"] == sample_work_item["id"]
        assert result["executor"] == "goose_wrapper"
        assert "execution_time" in result
        assert result["profile_used"] == "default"
        assert result["provider"] == "anthropic"

    @pytest.mark.asyncio
    async def test_dry_run_generates_simulated_files(
        self, goose_wrapper_dry_run, sample_work_item
    ):
        """Test that dry run generates appropriate simulated files"""
        result = await goose_wrapper_dry_run.execute_work(sample_work_item)

        assert "files_changed" in result
        # Feature type should generate feature-related files
        assert len(result["files_changed"]) > 0

    @pytest.mark.asyncio
    async def test_dry_run_with_bug_fix(
        self, goose_wrapper_dry_run, sample_bug_fix_item
    ):
        """Test dry run with bug fix work item"""
        result = await goose_wrapper_dry_run.execute_work(sample_bug_fix_item)

        assert result["success"] is True
        assert result["simulated"] is True
        # Bug fix should generate different files
        files = result["files_changed"]
        assert any("test" in f.lower() for f in files)


# ============================================================================
# Prompt Generation Tests
# ============================================================================


class TestGooseWrapperPromptGeneration:
    """Tests for prompt generation"""

    def test_create_task_prompt_includes_title(
        self, goose_wrapper, sample_work_item
    ):
        """Test that prompt includes task title"""
        prompt = goose_wrapper._create_task_prompt(sample_work_item)

        assert sample_work_item["title"] in prompt
        assert "Add user authentication" in prompt

    def test_create_task_prompt_includes_type(
        self, goose_wrapper, sample_work_item
    ):
        """Test that prompt includes task type"""
        prompt = goose_wrapper._create_task_prompt(sample_work_item)

        assert sample_work_item["type"] in prompt
        assert "feature" in prompt

    def test_create_task_prompt_includes_priority(
        self, goose_wrapper, sample_work_item
    ):
        """Test that prompt includes priority"""
        prompt = goose_wrapper._create_task_prompt(sample_work_item)

        assert str(sample_work_item["priority"]) in prompt
        assert "4/5" in prompt

    def test_create_task_prompt_includes_description(
        self, goose_wrapper, sample_work_item
    ):
        """Test that prompt includes description"""
        prompt = goose_wrapper._create_task_prompt(sample_work_item)

        assert sample_work_item["description"] in prompt

    def test_create_task_prompt_includes_context(
        self, goose_wrapper, sample_work_item
    ):
        """Test that prompt includes context as JSON"""
        prompt = goose_wrapper._create_task_prompt(sample_work_item)

        # Context should be serialized
        assert "auth" in prompt
        assert "src/auth.py" in prompt

    def test_create_task_prompt_sugar_branding(
        self, goose_wrapper, sample_work_item
    ):
        """Test that prompt includes Sugar branding"""
        prompt = goose_wrapper._create_task_prompt(sample_work_item)

        assert "Sugar" in prompt
        assert "autonomous" in prompt.lower()


# ============================================================================
# Output Parsing Tests
# ============================================================================


class TestGooseWrapperOutputParsing:
    """Tests for output parsing"""

    def test_parse_empty_output(self, goose_wrapper):
        """Test parsing empty output"""
        result = goose_wrapper._parse_goose_output("")

        assert result["response"] == ""
        assert result["files_changed"] == []
        assert result["summary"] == ""
        assert result["actions_taken"] == []

    def test_parse_output_with_files(self, goose_wrapper):
        """Test parsing output with file modifications"""
        output = """
I'll help you with that task.

Looking at the codebase, I can see the issue.

I've created src/auth.py with the authentication logic.
Updated tests/test_auth.py with unit tests.
Modified README.md with documentation.

✅ Successfully completed the implementation.
"""
        result = goose_wrapper._parse_goose_output(output)

        assert len(result["actions_taken"]) > 0
        assert "Successfully completed" in result["summary"]

    def test_parse_output_with_success_indicators(self, goose_wrapper):
        """Test parsing output with success indicators"""
        output = """
✅ Successfully implemented the feature
✓ Added error handling
Fixed the null pointer issue
Completed all requested changes
"""
        result = goose_wrapper._parse_goose_output(output)

        assert len(result["actions_taken"]) >= 2
        assert result["summary"] != ""

    def test_parse_output_captures_response(self, goose_wrapper):
        """Test that parser captures Goose's response"""
        output = """
I'll analyze the code and implement the solution.

First, I need to understand the existing structure.

Looking at the codebase, I can see several opportunities for improvement.

I've implemented the changes you requested.
"""
        result = goose_wrapper._parse_goose_output(output)

        assert result["response"] != ""
        assert "I'll" in result["response"] or "Looking at" in result["response"]


# ============================================================================
# Execution Tests
# ============================================================================


class TestGooseWrapperExecution:
    """Tests for actual execution (mocked)"""

    @pytest.mark.asyncio
    async def test_execute_work_success(self, goose_wrapper, sample_work_item):
        """Test successful work execution"""
        mock_process = MagicMock()
        mock_process.pid = 12345
        mock_process.returncode = 0
        mock_process.communicate = AsyncMock(
            return_value=(
                "I've completed the task.\nSuccessfully implemented".encode("utf-8"),
                b"",
            )
        )

        with patch("asyncio.create_subprocess_exec", return_value=mock_process):
            with patch("os.unlink"):  # Mock file cleanup
                result = await goose_wrapper.execute_work(sample_work_item)

        assert result["success"] is True
        assert result["work_item_id"] == sample_work_item["id"]
        assert result["executor"] == "goose_wrapper"
        assert "execution_time" in result

    @pytest.mark.asyncio
    async def test_execute_work_failure(self, goose_wrapper, sample_work_item):
        """Test failed work execution"""
        mock_process = MagicMock()
        mock_process.pid = 12345
        mock_process.returncode = 1
        mock_process.communicate = AsyncMock(
            return_value=(b"", b"Error: Provider authentication failed")
        )

        with patch("asyncio.create_subprocess_exec", return_value=mock_process):
            with patch("os.unlink"):
                result = await goose_wrapper.execute_work(sample_work_item)

        assert result["success"] is False
        assert "error" in result["result"]

    @pytest.mark.asyncio
    async def test_execute_work_timeout(self, goose_wrapper, sample_work_item):
        """Test work execution timeout"""
        mock_process = MagicMock()
        mock_process.pid = 12345
        mock_process.kill = MagicMock()
        mock_process.communicate = AsyncMock(
            side_effect=asyncio.TimeoutError()
        )

        with patch("asyncio.create_subprocess_exec", return_value=mock_process):
            with patch("asyncio.wait_for", side_effect=asyncio.TimeoutError()):
                with patch("os.unlink"):
                    result = await goose_wrapper.execute_work(sample_work_item)

        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_execute_work_exception(self, goose_wrapper, sample_work_item):
        """Test work execution with unexpected exception"""
        with patch(
            "asyncio.create_subprocess_exec",
            side_effect=Exception("Unexpected error"),
        ):
            result = await goose_wrapper.execute_work(sample_work_item)

        assert result["success"] is False
        assert "error" in result
        assert "Unexpected error" in result["error"]


# ============================================================================
# Configuration Tests
# ============================================================================


class TestGooseWrapperConfiguration:
    """Tests for configuration handling"""

    def test_different_providers(self):
        """Test different provider configurations"""
        providers = ["openai", "anthropic", "openrouter"]

        for provider in providers:
            config = {"provider": provider, "model": "test-model"}
            wrapper = GooseWrapper(config)
            assert wrapper.provider == provider

    def test_session_configuration(self):
        """Test session configuration options"""
        config = {
            "session_name": "my-custom-session",
            "resume_session": False,
        }
        wrapper = GooseWrapper(config)

        assert wrapper.session_name == "my-custom-session"
        assert wrapper.resume_session is False

    def test_profile_configuration(self):
        """Test profile configuration"""
        config = {"profile": "coding-expert"}
        wrapper = GooseWrapper(config)

        assert wrapper.profile == "coding-expert"


# ============================================================================
# Integration Tests (Simulated)
# ============================================================================


class TestGooseWrapperIntegration:
    """Integration tests for GooseWrapper"""

    @pytest.mark.asyncio
    async def test_full_workflow_dry_run(
        self, goose_wrapper_dry_run, sample_work_item
    ):
        """Test complete workflow in dry run mode"""
        # Execute work
        result = await goose_wrapper_dry_run.execute_work(sample_work_item)

        # Verify all expected fields
        assert result["success"] is True
        assert result["work_item_id"] == sample_work_item["id"]
        assert result["executor"] == "goose_wrapper"
        assert result["profile_used"] == "default"
        assert result["provider"] == "anthropic"
        assert result["model"] == "claude-3-sonnet"
        assert "timestamp" in result
        assert "execution_time" in result

    @pytest.mark.asyncio
    async def test_result_format_compatibility(
        self, goose_wrapper_dry_run, sample_work_item
    ):
        """Test that result format is compatible with Sugar workflow"""
        result = await goose_wrapper_dry_run.execute_work(sample_work_item)

        # Required fields for Sugar workflow
        required_fields = [
            "success",
            "work_item_id",
            "timestamp",
            "execution_time",
            "output",
            "files_changed",
            "summary",
            "actions_taken",
        ]

        for field in required_fields:
            assert field in result, f"Missing required field: {field}"


# ============================================================================
# File Generation Tests
# ============================================================================


class TestGooseWrapperFileGeneration:
    """Tests for simulated file generation"""

    def test_generate_files_for_bug_fix(self, goose_wrapper):
        """Test file generation for bug_fix type"""
        work_item = {"type": "bug_fix"}
        files = goose_wrapper._generate_simulated_files(work_item)

        assert len(files) > 0
        assert any("test" in f.lower() for f in files)

    def test_generate_files_for_feature(self, goose_wrapper):
        """Test file generation for feature type"""
        work_item = {"type": "feature"}
        files = goose_wrapper._generate_simulated_files(work_item)

        assert len(files) > 0
        assert any("feature" in f.lower() for f in files)

    def test_generate_files_for_documentation(self, goose_wrapper):
        """Test file generation for documentation type"""
        work_item = {"type": "documentation"}
        files = goose_wrapper._generate_simulated_files(work_item)

        assert len(files) > 0
        assert any(".md" in f for f in files)

    def test_generate_files_for_unknown_type(self, goose_wrapper):
        """Test file generation for unknown type"""
        work_item = {"type": "unknown_type"}
        files = goose_wrapper._generate_simulated_files(work_item)

        assert len(files) > 0  # Should return default files

