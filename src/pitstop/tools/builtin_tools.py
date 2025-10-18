"""Built-in tools for agents."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from pitstop.core.tools import BaseTool
from pitstop.utils.logger import get_logger

logger = get_logger(__name__)


class ReadFileTool(BaseTool):
    """Tool for reading files from the filesystem or sandbox."""

    name = "read_file"
    description = "Read the contents of a file from the filesystem"
    category = "filesystem"

    async def execute(self, file_path: str, context: Optional[Any] = None) -> Dict[str, Any]:
        """Read file contents."""
        try:
            # Check if we have a Daytona sandbox in context
            if context and hasattr(context, "sandbox") and context.sandbox is not None:
                sandbox = context.sandbox
                content = sandbox.fs.download_file(file_path)
                return {
                    "success": True,
                    "content": content,
                    "path": file_path,
                    "source": "sandbox",
                }
            else:
                # Read from local filesystem
                path = Path(file_path)
                if not path.exists():
                    return {
                        "success": False,
                        "error": f"File not found: {file_path}",
                    }

                content = path.read_text(encoding='utf-8')
                return {
                    "success": True,
                    "content": content,
                    "path": file_path,
                    "size": len(content),
                    "source": "local",
                }

        except Exception as e:
            logger.error("read_file_failed", path=file_path, error=str(e))
            return {
                "success": False,
                "error": str(e),
            }


class WriteFileTool(BaseTool):
    """Tool for writing files to the filesystem or sandbox."""

    name = "write_file"
    description = "Write content to a file in the filesystem"
    category = "filesystem"

    async def execute(
        self, file_path: str, content: str, context: Optional[Any] = None
    ) -> Dict[str, Any]:
        """Write file contents."""
        try:
            # Check if we have a Daytona sandbox in context
            if context and hasattr(context, "sandbox") and context.sandbox is not None:
                sandbox = context.sandbox
                # Create temp file and upload
                import tempfile

                with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".tmp", encoding='utf-8') as f:
                    f.write(content)
                    temp_path = f.name

                sandbox.fs.upload_file(temp_path, file_path)
                os.unlink(temp_path)

                return {
                    "success": True,
                    "path": file_path,
                    "size": len(content),
                    "source": "sandbox",
                }
            else:
                # Write to local filesystem
                path = Path(file_path)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding='utf-8')

                return {
                    "success": True,
                    "path": file_path,
                    "size": len(content),
                    "source": "local",
                }

        except Exception as e:
            logger.error("write_file_failed", path=file_path, error=str(e))
            return {
                "success": False,
                "error": str(e),
            }


class ListFilesTool(BaseTool):
    """Tool for listing files in a directory."""

    name = "list_files"
    description = "List files in a directory"
    category = "filesystem"

    async def execute(
        self, directory: str = ".", pattern: str = "*", context: Optional[Any] = None
    ) -> Dict[str, Any]:
        """List files in directory."""
        try:
            if context and hasattr(context, "sandbox") and context.sandbox is not None:
                sandbox = context.sandbox
                files = sandbox.fs.list_files(directory)
                file_list = [{"name": f.name, "type": "file" if f.is_file else "dir"} for f in files]

                return {
                    "success": True,
                    "directory": directory,
                    "files": file_list,
                    "count": len(file_list),
                    "source": "sandbox",
                }
            else:
                # List from local filesystem
                path = Path(directory)
                if not path.exists():
                    return {
                        "success": False,
                        "error": f"Directory not found: {directory}",
                    }

                files = list(path.glob(pattern))
                file_list = [
                    {
                        "name": f.name,
                        "type": "file" if f.is_file() else "dir",
                        "size": f.stat().st_size if f.is_file() else 0,
                    }
                    for f in files
                ]

                return {
                    "success": True,
                    "directory": directory,
                    "files": file_list,
                    "count": len(file_list),
                    "source": "local",
                }

        except Exception as e:
            logger.error("list_files_failed", directory=directory, error=str(e))
            return {
                "success": False,
                "error": str(e),
            }


class ExecuteCodeTool(BaseTool):
    """Tool for executing code in a sandbox."""

    name = "execute_code"
    description = "Execute code in a Daytona sandbox"
    category = "execution"

    async def execute(
        self, code: str, language: str = "python", context: Optional[Any] = None
    ) -> Dict[str, Any]:
        """Execute code in sandbox."""
        try:
            if not context or not hasattr(context, "sandbox") or context.sandbox is None:
                return {
                    "success": False,
                    "error": "Sandbox execution requires Daytona sandbox in context",
                }

            sandbox = context.sandbox

            if language == "python":
                result = sandbox.process.code_run(code)
            else:
                result = sandbox.process.exec(code)

            return {
                "success": True,
                "result": result.result,
                "exit_code": result.exit_code,
                "language": language,
            }

        except Exception as e:
            logger.error("execute_code_failed", language=language, error=str(e))
            return {
                "success": False,
                "error": str(e),
            }


class SearchCodeTool(BaseTool):
    """Tool for searching code patterns."""

    name = "search_code"
    description = "Search for patterns in code files"
    category = "analysis"

    async def execute(
        self, query: str, file_pattern: str = "*.py", context: Optional[Any] = None
    ) -> Dict[str, Any]:
        """Search for code patterns."""
        try:
            results = []

            if context and hasattr(context, "sandbox") and context.sandbox is not None:
                sandbox = context.sandbox
                search_results = sandbox.fs.search_files(query, file_pattern)

                for match in search_results:
                    results.append(
                        {
                            "file": match.file,
                            "line": match.line,
                            "content": match.content,
                        }
                    )

                return {
                    "success": True,
                    "query": query,
                    "matches": results,
                    "count": len(results),
                    "source": "sandbox",
                }
            else:
                # Local search (basic implementation)
                from pathlib import Path

                path = Path(".")
                for file_path in path.rglob(file_pattern):
                    if file_path.is_file():
                        try:
                            content = file_path.read_text(encoding='utf-8', errors='ignore')
                            lines = content.split("\n")
                            for i, line in enumerate(lines, 1):
                                if query.lower() in line.lower():
                                    results.append(
                                        {
                                            "file": str(file_path),
                                            "line": i,
                                            "content": line.strip(),
                                        }
                                    )
                        except:
                            pass

                return {
                    "success": True,
                    "query": query,
                    "matches": results,
                    "count": len(results),
                    "source": "local",
                }

        except Exception as e:
            logger.error("search_code_failed", query=query, error=str(e))
            return {
                "success": False,
                "error": str(e),
            }


class ParseJsonTool(BaseTool):
    """Tool for parsing JSON data."""

    name = "parse_json"
    description = "Parse and validate JSON data"
    category = "data"

    async def execute(self, json_string: str) -> Dict[str, Any]:
        """Parse JSON string."""
        try:
            data = json.loads(json_string)
            return {
                "success": True,
                "data": data,
                "type": type(data).__name__,
            }
        except json.JSONDecodeError as e:
            return {
                "success": False,
                "error": f"Invalid JSON: {str(e)}",
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
            }


class FormatCodeTool(BaseTool):
    """Tool for formatting code."""

    name = "format_code"
    description = "Format code according to language standards"
    category = "formatting"

    async def execute(self, code: str, language: str = "python") -> Dict[str, Any]:
        """Format code."""
        try:
            if language == "python":
                # Basic Python formatting (can be enhanced with black/autopep8)
                lines = code.split("\n")
                formatted_lines = [line.rstrip() for line in lines]
                formatted_code = "\n".join(formatted_lines)

                return {
                    "success": True,
                    "code": formatted_code,
                    "language": language,
                }
            else:
                # For other languages, return as-is for now
                return {
                    "success": True,
                    "code": code,
                    "language": language,
                    "note": "Formatting not yet implemented for this language",
                }

        except Exception as e:
            logger.error("format_code_failed", language=language, error=str(e))
            return {
                "success": False,
                "error": str(e),
            }


def register_builtin_tools():
    """Register all built-in tools with the global registry."""
    from pitstop.core.tools import get_tool_registry

    registry = get_tool_registry()

    tools = [
        ReadFileTool(),
        WriteFileTool(),
        ListFilesTool(),
        ExecuteCodeTool(),
        SearchCodeTool(),
        ParseJsonTool(),
        FormatCodeTool(),
    ]

    for tool in tools:
        registry.register(tool)

    logger.info("builtin_tools_registered", count=len(tools))
