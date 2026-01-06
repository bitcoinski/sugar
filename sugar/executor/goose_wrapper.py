"""
Goose CLI Wrapper - Execute development tasks with Goose AI agent

This executor provides an alternative to Claude Code, allowing Sugar to use
Goose (https://github.com/block/goose) as the backend AI agent for task execution.
"""

import asyncio
import json
import logging
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import BaseExecutor

logger = logging.getLogger(__name__)


class GooseWrapper(BaseExecutor):
    """Wrapper for Goose CLI execution with session and profile support"""

    def __init__(self, config: dict):
        """
        Initialize the Goose wrapper.

        Args:
            config: Configuration dictionary containing:
                - command: Path to goose CLI (default: "goose")
                - timeout: Execution timeout in seconds (default: 1800)
                - profile: Goose profile to use (default: "default")
                - provider: AI provider (openai, anthropic, openrouter)
                - model: Model to use with the provider
                - dry_run: Whether to simulate execution
        """
        super().__init__(config)

        self.command = config.get("command", "goose")
        self.timeout = config.get("timeout", 1800)
        self.profile = config.get("profile", "default")
        self.provider = config.get("provider", "openai")
        self.model = config.get("model", "gpt-4o")

        # Session management
        self.session_name = config.get("session_name", "sugar-session")
        self.resume_session = config.get("resume_session", True)

        # Working directory
        self.working_directory = config.get("working_directory", os.getcwd())

        logger.debug(f"🦢 Goose wrapper initialized: {self.command}")
        logger.debug(f"🧪 Dry run mode: {self.dry_run}")
        logger.debug(f"📋 Profile: {self.profile}")
        logger.debug(f"🤖 Provider: {self.provider}, Model: {self.model}")

    async def execute_work(self, work_item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a work item using Goose CLI.

        Args:
            work_item: Work item dictionary containing task details

        Returns:
            Result dictionary with execution details
        """
        if self.dry_run:
            return await self._simulate_execution(work_item)

        try:
            return await self._execute_goose_work(work_item)

        except Exception as e:
            logger.error(f"Goose execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "work_item_id": work_item["id"],
                "executor": "goose_wrapper",
                "output": "",
                "files_changed": [],
                "summary": f"Execution failed: {e}",
                "actions_taken": [],
            }

    async def validate(self) -> bool:
        """
        Validate that Goose CLI is available and working.

        Returns:
            True if Goose CLI is ready, False otherwise
        """
        try:
            process = await asyncio.create_subprocess_exec(
                self.command,
                "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await process.communicate()

            if process.returncode == 0:
                version_info = stdout.decode("utf-8").strip()
                logger.info(f"✅ Goose CLI validated: {version_info}")
                return True
            else:
                logger.error(
                    f"❌ Goose CLI validation failed: {stderr.decode('utf-8')}"
                )
                return False

        except FileNotFoundError:
            logger.error(f"❌ Goose CLI not found at: {self.command}")
            logger.error("Install Goose: https://github.com/block/goose")
            return False

        except Exception as e:
            logger.error(f"❌ Goose CLI validation error: {e}")
            return False

    async def _execute_goose_work(self, work_item: Dict[str, Any]) -> Dict[str, Any]:
        """Execute work item using Goose CLI"""
        start_time = datetime.now(timezone.utc)

        # Create task prompt
        task_prompt = self._create_task_prompt(work_item)

        # Execute with Goose
        result = await self._execute_goose_cli(task_prompt, work_item)

        execution_time = (datetime.now(timezone.utc) - start_time).total_seconds()

        # Parse Goose output
        parsed_output = self._parse_goose_output(result.get("stdout", ""))

        return {
            "success": result.get("success", False),
            "result": result,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "work_item_id": work_item["id"],
            "execution_time": execution_time,
            "executor": "goose_wrapper",
            "output": result.get("stdout", ""),
            "goose_response": parsed_output.get("response", ""),
            "files_changed": parsed_output.get("files_changed", []),
            "summary": parsed_output.get("summary", ""),
            "actions_taken": parsed_output.get("actions_taken", []),
            "profile_used": self.profile,
            "provider": self.provider,
            "model": self.model,
        }

    def _create_task_prompt(self, work_item: Dict[str, Any]) -> str:
        """
        Create a structured prompt for Goose with embedded task details.

        Args:
            work_item: Work item dictionary

        Returns:
            Formatted prompt string
        """
        context_json = json.dumps(work_item.get("context", {}), indent=2)

        prompt = f"""# Sugar Autonomous Development Task

Hello! I'm working with Sugar, an autonomous development system. I have a specific task to implement.

## Task Information
- **Type**: {work_item['type']}
- **Priority**: {work_item['priority']}/5
- **Title**: {work_item['title']}
- **ID**: {work_item['id']}
- **Source**: {work_item.get('source', 'manual')}

## Task Description
{work_item['description']}

## Task Context
{context_json}

## Instructions
Please implement this task by:

1. **Analyze the task** and understand the requirements
2. **Implement the solution** following best practices
3. **Test the implementation** if applicable
4. **Document any important changes** in comments or commit messages
5. **Report back** with a summary of what was accomplished

## Important Notes
- This is an autonomous development session powered by Sugar
- Focus on the specific task requirements provided above
- Follow existing code patterns and conventions in this project
- Make actual file changes to complete the task

---
*This task is being executed by Sugar via Goose - an autonomous development system.*
"""
        return prompt.strip()

    async def _execute_goose_cli(
        self, prompt: str, work_item: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute the Goose CLI command with the given prompt.

        Args:
            prompt: The task prompt to send to Goose
            work_item: The work item being executed

        Returns:
            Dictionary with execution results
        """
        start_time = datetime.now(timezone.utc)

        # Write prompt to a temporary file for Goose to read
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".md", delete=False
        ) as prompt_file:
            prompt_file.write(prompt)
            prompt_file_path = prompt_file.name

        try:
            # Build Goose command
            # Using 'goose run' with --text for non-interactive execution
            cmd = [
                self.command,
                "run",
                "--text",
                prompt,
            ]

            # Add profile if specified
            if self.profile and self.profile != "default":
                cmd.extend(["--profile", self.profile])

            # Add session name for potential continuation
            if self.session_name:
                cmd.extend(["--name", f"{self.session_name}-{work_item['id'][:8]}"])

            logger.debug(f"🦢 Executing Goose CLI: {' '.join(cmd[:4])}...")
            logger.debug(f"📁 Working directory: {self.working_directory}")
            logger.debug(f"⏱️ Timeout set to: {self.timeout}s")

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.working_directory,
            )

            logger.debug(f"🚀 Goose process started (PID: {process.pid})")

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=self.timeout,
                )
            except asyncio.TimeoutError:
                logger.error(f"⏰ Goose CLI execution timed out after {self.timeout}s")
                process.kill()
                raise Exception(f"Goose CLI execution timed out after {self.timeout}s")

            execution_time = (datetime.now(timezone.utc) - start_time).total_seconds()

            stdout_text = stdout.decode("utf-8")
            stderr_text = stderr.decode("utf-8")

            logger.debug(f"✅ Goose process completed in {execution_time:.2f}s")
            logger.debug(f"📤 Return code: {process.returncode}")
            logger.debug(f"📤 Stdout length: {len(stdout_text)} characters")

            if stdout_text:
                stdout_lines = stdout_text.split("\n")
                stdout_preview = "\n".join(stdout_lines[:5])
                logger.debug(f"📤 Stdout preview:\n{stdout_preview}")

            if stderr_text:
                logger.debug(f"⚠️ Stderr: {stderr_text[:500]}")

            if process.returncode == 0:
                logger.debug("✅ Goose execution successful")
                return {
                    "stdout": stdout_text,
                    "stderr": stderr_text,
                    "returncode": process.returncode,
                    "execution_time": execution_time,
                    "success": True,
                    "command": " ".join(cmd[:4]) + "...",
                    "working_directory": self.working_directory,
                }
            else:
                logger.error(
                    f"❌ Goose CLI failed with return code {process.returncode}"
                )
                logger.error(f"❌ Error output: {stderr_text}")
                return {
                    "stdout": stdout_text,
                    "stderr": stderr_text,
                    "returncode": process.returncode,
                    "execution_time": execution_time,
                    "success": False,
                    "error": stderr_text or f"Exit code: {process.returncode}",
                }

        finally:
            # Clean up temp file
            try:
                os.unlink(prompt_file_path)
            except OSError:
                pass

    def _parse_goose_output(self, output: str) -> Dict[str, Any]:
        """
        Parse Goose's output to extract meaningful information.

        Args:
            output: Raw output from Goose CLI

        Returns:
            Dictionary with parsed response, files_changed, summary, actions_taken
        """
        if not output:
            return {
                "response": "",
                "files_changed": [],
                "summary": "",
                "actions_taken": [],
            }

        lines = output.split("\n")

        response_lines = []
        files_changed = []
        actions_taken = []
        in_response = False

        for line in lines:
            line_stripped = line.strip()

            if not line_stripped:
                continue

            # Detect start of Goose's response
            if any(
                phrase in line_stripped.lower()
                for phrase in [
                    "i'll",
                    "let me",
                    "i'm going to",
                    "i will",
                    "looking at",
                    "i can see",
                    "i have",
                    "i've",
                    "successfully",
                    "completed",
                ]
            ):
                in_response = True
                response_lines.append(line_stripped)
                continue

            # Capture file operations
            if any(
                phrase in line_stripped.lower()
                for phrase in [
                    "wrote to",
                    "created",
                    "updated",
                    "modified",
                    "edited",
                    "saved",
                ]
            ):
                # Extract file paths
                file_extensions = [
                    ".py",
                    ".js",
                    ".ts",
                    ".tsx",
                    ".jsx",
                    ".md",
                    ".json",
                    ".yaml",
                    ".yml",
                    ".txt",
                    ".html",
                    ".css",
                    ".go",
                    ".rs",
                ]
                for ext in file_extensions:
                    if ext in line_stripped:
                        # Extract file path using regex
                        matches = re.findall(r"[\w./\\-]+\\" + ext[1:] + r"\b", line)
                        for match in matches:
                            clean_file = match.strip(".,;:()[]{}")
                            if clean_file and clean_file not in files_changed:
                                files_changed.append(clean_file)
                        break
                actions_taken.append(line_stripped)

            # Capture success indicators
            if any(
                phrase in line_stripped.lower()
                for phrase in [
                    "✅",
                    "✓",
                    "successfully",
                    "completed",
                    "added",
                    "fixed",
                    "implemented",
                ]
            ):
                actions_taken.append(line_stripped)

            # Include in response if we're in that section
            if in_response:
                response_lines.append(line_stripped)

        # Generate summary
        summary = ""
        if actions_taken:
            summary = actions_taken[0].lstrip("✅✓ ").strip()

        return {
            "response": "\n".join(response_lines[-20:]),  # Last 20 lines
            "files_changed": list(set(files_changed)),
            "summary": summary,
            "actions_taken": actions_taken[:10],  # Top 10 actions
        }

    async def _simulate_execution(self, work_item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Simulate Goose execution for dry run mode.

        Args:
            work_item: Work item to simulate

        Returns:
            Simulated result dictionary
        """
        logger.debug(
            f"🧪 SIMULATION: Goose executing {work_item['type']} - {work_item['title']}"
        )

        # Simulate execution time
        execution_time = 2.0 + (hash(work_item["id"]) % 10)
        await asyncio.sleep(2.0)

        simulation_result = {
            "success": True,
            "simulated": True,
            "result": {
                "stdout": f"SIMULATION: Goose completed {work_item['type']} task",
                "actions_taken": [
                    "Analyzed task requirements",
                    "Implemented solution following best practices",
                    "Added appropriate error handling",
                    "Updated documentation",
                ],
                "files_modified": self._generate_simulated_files(work_item),
                "summary": f"Successfully completed {work_item['title']} - simulation",
                "execution_time": execution_time,
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "work_item_id": work_item["id"],
            "execution_time": execution_time,
            "executor": "goose_wrapper",
            "output": "Simulation completed",
            "files_changed": self._generate_simulated_files(work_item),
            "summary": f"Simulated: {work_item['title']}",
            "actions_taken": ["Simulation only - no actual changes made"],
            "profile_used": self.profile,
            "provider": self.provider,
            "model": self.model,
        }

        logger.info(f"✅ SIMULATION: Goose task completed in {execution_time:.1f}s")
        return simulation_result

    def _generate_simulated_files(self, work_item: Dict[str, Any]) -> List[str]:
        """Generate realistic file names for simulation"""
        task_type = work_item["type"].lower()

        file_patterns = {
            "bug_fix": ["src/components/buggy_component.py", "tests/test_fix.py"],
            "feature": ["src/features/new_feature.py", "src/api/feature_endpoint.py"],
            "test": [
                "tests/test_new_functionality.py",
                "tests/integration/test_api.py",
            ],
            "refactor": ["src/legacy_code.py", "src/improved_code.py"],
            "documentation": ["README.md", "docs/api_documentation.md"],
        }

        return file_patterns.get(task_type, ["src/generic_file.py"])

    def get_executor_type(self) -> str:
        """Get the type of this executor"""
        return "goose_wrapper"

