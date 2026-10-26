"""Drag and drop - both the mouse-event flavour and the HTML5 flavour.

There are two different drag mechanisms on the web and they need
different handling.
  * jQuery-UI style widgets listen to mousedown/mousemove/mouseup, so
    page.drag_and_drop() (or a manual mouse sequence) works.
  * Native HTML5 drag-and-drop listens to dragstart/dragover/drop and needs a
    DataTransfer object, which synthetic mouse moves never produce. For those you
    dispatch the events yourself.
"""
import pytest
from playwright.sync_api import Page, expect

@pytest.mark.ui
def test_mouse_based_drag_and_drop(page: Page):
    page.goto("https://jqueryui.com/resources/demos/droppable/default.html")

    expect(page.locator("#droppable")).to_contain_text("Drop here")
    page.drag_and_drop("#draggable", "#droppable")
    expect(page.locator("#droppable")).to_contain_text("Dropped!")

@pytest.mark.ui
def test_html5_drag_and_drop_via_datatransfer(page: Page):
    page.goto("https://the-internet.herokuapp.com/drag_and_drop")

    expect(page.locator("#column-a header")).to_have_text("A")
    expect(page.locator("#column-b header")).to_have_text("B")

    # A shared DataTransfer handle is what makes the HTML5 drop handler fire.
    data_transfer = page.evaluate_handle("() => new DataTransfer()")
    page.dispatch_event("#column-a", "dragstart", {"dataTransfer": data_transfer})
    page.dispatch_event("#column-b", "drop", {"dataTransfer": data_transfer})

    # The columns swap their headers after a successful drop.
    expect(page.locator("#column-a header")).to_have_text("B")
    expect(page.locator("#column-b header")).to_have_text("A")
