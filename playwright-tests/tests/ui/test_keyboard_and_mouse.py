"""Keyboard and mouse input.

Interview point: know which level of API to use.
  * locator.press()        - one key at an element, auto-waits. Default choice.
  * locator.fill()         - sets the value in one step; does NOT fire per-key events,
                             so it misses JS that listens on keydown/keyup
  * locator.type()/press_sequentially() - fires real per-key events; needed for
                             autocompletes and input masks
  * page.keyboard.*        - page-level, for modifier combos and shortcuts
  * page.mouse.*           - raw coordinates, last resort

test_more_validations.py already covers hover and dialog-on-click; this file adds the
keyboard and the non-left-click mouse paths.
"""
import pytest
from playwright.sync_api import Page, expect

BASE = "https://the-internet.herokuapp.com"


@pytest.mark.ui
def test_single_key_press(page: Page):
    page.goto(f"{BASE}/key_presses")
    target = page.locator("#target")

    target.press("Tab")
    expect(page.locator("#result")).to_have_text("You entered: TAB")

    target.press("ArrowLeft")
    expect(page.locator("#result")).to_have_text("You entered: LEFT")

    target.press("Space")
    expect(page.locator("#result")).to_have_text("You entered: SPACE")

@pytest.mark.ui
def test_fill_skips_key_events_but_type_does_not(page: Page):
    page.goto(f"{BASE}/key_presses")
    target = page.locator("#target")
    result = page.locator("#result")

    # fill() sets the value in one go - the page's keyup listener never fires
    target.fill("abc")
    expect(target).to_have_value("abc")
    expect(result).to_have_text("")

    # press_sequentially() sends a real keydown/keyup per character.
    target.press_sequentially("xyz")
    expect(result).to_have_text("You entered: Z")

@pytest.mark.ui
def test_modifier_combination(page: Page):
    page.goto(f"{BASE}/inputs")
    number_input = page.locator("input[type='number']")

    number_input.fill("123")
    number_input.press("Control+a")       # select all, then overwrite
    number_input.press_sequentially("456")
    expect(number_input).to_have_value("456")


@pytest.mark.ui
def test_arrow_keys_drive_a_slider(page: Page):
    page.goto(f"{BASE}/horizontal_slider")
    slider = page.locator("input[type='range']")

    slider.click()                         # focus it first; keys go to the focused element
    for _ in range(4):
        slider.press("ArrowRight")

    # The slider steps by 0.5, and clicking the middle lands it on 2.5.
    expect(page.locator("#range")).to_have_text("4.5")


@pytest.mark.ui
def test_right_click_context_menu(page: Page):
    page.goto(f"{BASE}/context_menu")

    messages = []
    page.once("dialog", lambda dialog: (messages.append(dialog.message), dialog.accept()))
    page.locator("#hot-spot").click(button="right")

    assert messages == ["You selected a context menu"]


@pytest.mark.ui
def test_hover_reveals_hidden_content(page: Page):
    page.goto(f"{BASE}/hovers")
    first_figure = page.locator("div.figure").first

    expect(first_figure.locator(".figcaption")).to_be_hidden()
    first_figure.hover()
    expect(first_figure.locator(".figcaption")).to_be_visible()
    expect(first_figure.locator("h5")).to_have_text("name: user1")
