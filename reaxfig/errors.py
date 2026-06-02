from __future__ import annotations


class ReaxfigError(Exception):
    stage: str = "general"
    exit_code: int = 1

    def __init__(self, message: str, hint: str | None = None) -> None:
        self.message = message
        self.hint = hint
        super().__init__(message)

    def format(self) -> str:
        msg = f"ERROR [{self.stage}] {self.message}"
        if self.hint:
            msg += f"\n  提示: {self.hint}"
        return msg


class SpecError(ReaxfigError):
    stage = "spec"
    exit_code = 1


class RenderError(ReaxfigError):
    stage = "render"
    exit_code = 2


class LayoutError(ReaxfigError):
    stage = "layout"
    exit_code = 2


class PaintError(ReaxfigError):
    stage = "paint"
    exit_code = 2


class IOIssue(ReaxfigError):  # noqa: N818  (spec name; ruff prefers *Error suffix)
    stage = "io"
    exit_code = 3
