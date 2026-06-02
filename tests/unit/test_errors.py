import pytest

from reaxfig.errors import (
    IOIssue,
    LayoutError,
    PaintError,
    ReaxfigError,
    RenderError,
    SpecError,
)


def test_reaxfig_error_stores_message_and_hint():
    e = ReaxfigError("something broke", hint="try this")
    assert e.message == "something broke"
    assert e.hint == "try this"
    assert str(e) == "something broke"


def test_reaxfig_error_format_includes_stage_and_hint():
    e = SpecError("bad id 'X Y'", hint="use [A-Za-z0-9_]+")
    out = e.format()
    assert out == "ERROR [spec] bad id 'X Y'\n  提示: use [A-Za-z0-9_]+"


def test_reaxfig_error_format_omits_hint_when_none():
    e = SpecError("plain failure")
    assert e.format() == "ERROR [spec] plain failure"


@pytest.mark.parametrize(
    ("cls", "stage", "exit_code"),
    [
        (SpecError, "spec", 1),
        (RenderError, "render", 2),
        (LayoutError, "layout", 2),
        (PaintError, "paint", 2),
        (IOIssue, "io", 3),
    ],
)
def test_subclass_stage_and_exit_code(cls, stage, exit_code):
    e = cls("msg")
    assert e.stage == stage
    assert e.exit_code == exit_code
    assert isinstance(e, ReaxfigError)
