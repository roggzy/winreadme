"""Finding code blocks in Markdown."""

import pytest
from winreadme.markdown import parse_blocks


@pytest.mark.parametrize(
    "info, language",
    [
        ("bash", "bash"),
        ("Bash", "bash"),
        ('bash title="x"', "bash"),
        ("{.bash}", "bash"),
        ("shell-session", "shell-session"),
        ("", ""),
    ],
)
def test_reads_the_language(info, language):
    assert parse_blocks(f"```{info}\nls\n```")[0].language == language


def test_tilde_and_longer_fences():
    (block,) = parse_blocks("~~~~bash\n~~~\nls\n~~~~")
    assert block.lines == [(2, "~~~"), (3, "ls")]


def test_block_inside_a_list():
    (block,) = parse_blocks("1. Install:\n\n   ```bash\n   ls\n   ```\n")
    assert block.lines == [(4, "   ls")]
    assert block.lead_in == "1. Install:"


def test_one_line_code_is_not_a_block():
    assert parse_blocks("```ls```\ntext\n") == []


def test_headings_nest():
    (block,) = parse_blocks("# App\n## Install\n### Old\n### New\n```bash\nls\n```")
    assert [title for _, title in block.headings] == ["App", "Install", "New"]


def test_a_comment_in_a_block_is_not_a_heading():
    first, second = parse_blocks("```bash\n# Linux\n```\n```bash\nls\n```")
    assert second.headings == ()


def test_text_around_a_block():
    (block,) = parse_blocks("Run this:\n\n```bash\nls\n```\n\nThen that.\nMore.\n")
    assert (block.lead_in, block.follow_up) == ("Run this:", "Then that.")

def test_setext_headings_name_the_section():
    (block,) = parse_blocks("Install\n=======\n\n```bash\nls\n```\n")
    assert [title for _, title in block.headings] == ["Install"]
    (block,) = parse_blocks("Usage\n-----\n\n```bash\nls\n```\n")
    assert [title for _, title in block.headings] == ["Usage"]


def test_yaml_frontmatter_is_skipped():
    (block,) = parse_blocks("---\ntitle: Example\n---\n\n```bash\nls\n```\n")
    assert block.headings == ()


def test_thematic_break_is_not_a_heading():
    (block,) = parse_blocks("Some prose.\n\n---\n\n```bash\nls\n```\n")
    assert block.headings == ()


@pytest.mark.parametrize(
    "text",
    [
        "- Tested on Linux\n---",
        "1. Tested on Linux\n---",
        "- Tested\n  on Linux\n---",
        "- Tested\non Linux\n---",
        "- Tested\n\n  Only on Linux\n---",
        "- Tested on Linux\n===",
        "> Tested on Linux\n---",
        "> - Tested on Linux\n> ---",
    ],
)
def test_a_line_under_a_list_or_a_quote_is_not_a_heading(text):
    (block,) = parse_blocks(f"# App\n\n{text}\n```bash\ntouch a.txt\n```\n")
    assert [title for _, title in block.headings] == ["App"]


@pytest.mark.parametrize(
    "text, line",
    [
        ("- Tested on Linux\n\nmacOS\n---", 4),
        ("- Tested on Linux\n---\nmacOS\n---", 4),
        ("- Tested on Linux\n***\nmacOS\n---", 4),
        ("- - -\nmacOS\n---", 3),
        ("- Tested on Linux\n# App\n  macOS\n---", 4),
        ("> Tested on Linux\n\nmacOS\n---", 4),
        ("> macOS\n> ---", 2),
        ("-5 degrees\nmacOS\n---", 3),
    ],
)
def test_an_underlined_heading_after_a_list_or_in_a_quote(text, line):
    (block,) = parse_blocks(f"\n{text}\n```bash\ntouch a.txt\n```\n")
    assert block.headings[-1] == (line, "macOS")


def test_a_divider_under_a_list_does_not_hide_a_problem():
    from winreadme.checker import check_text

    text = "- Tested on Linux\n---\n```bash\ntouch a.txt\n```\n"
    assert [finding.found for finding in check_text(text)] == ["touch a.txt"]


def test_block_inside_a_quote():
    (block,) = parse_blocks("> **Note**\n> ```bash\n> touch a.txt\n> ```\n")
    assert block.language == "bash"
    assert block.lines == [(3, "touch a.txt")]
    assert block.lead_in == "**Note**"


def test_quoted_block_ends_when_the_quote_ends():
    (block,) = parse_blocks("> ```bash\n> touch a.txt\n\necho after\n")
    assert block.lines == [(2, "touch a.txt")]


def test_redirection_inside_an_ordinary_block_is_kept():
    (block,) = parse_blocks("```bash\necho hi > a.txt\n> not a quote\n```\n")
    assert block.lines == [(2, "echo hi > a.txt"), (3, "> not a quote")]


def test_html_pre_reports_command_on_original_line():
    from winreadme.checker import check_text

    text = '# Setup\n\n<pre><code class="language-bash">touch a.txt</code></pre>'
    (finding,) = check_text(text)
    assert finding.line == 3
    assert finding.found == "touch a.txt"


def test_multiline_pre_preserves_context_and_decodes_entities():
    text = (
        "# Setup\nRun this:\n<!-- winreadme: ignore touch -->\n"
        "<pre>\n<code class='highlight language-SH'>\n"
        "cd app &amp;&amp; touch a.txt\n</code>\n</pre>\nNext step"
    )
    (block,) = parse_blocks(text)
    assert block.language == "sh"
    assert block.lines == [(6, "cd app && touch a.txt")]
    assert block.headings == ((1, "Setup"),)
    assert block.ignores("touch")
    assert (block.lead_in, block.follow_up) == ("Run this:", "Next step")


def test_pre_inside_fence_is_literal():
    example = "<pre>touch a &amp;&amp; touch b</pre>"
    (block,) = parse_blocks(f"```html\n{example}\n```")
    assert block.language == "html"
    assert block.lines == [(2, example)]


def test_plain_quoted_pre_ends_before_next_block():
    first, second = parse_blocks("> <PRE>touch a</PRE>\n```sh\nls\n```")
    assert first.lines == [(1, "touch a")]
    assert second.lines == [(3, "ls")]


@pytest.mark.parametrize("tag", ["pre", "code"])
def test_non_shell_html_is_not_checked(tag):
    from winreadme.checker import check_text

    example = f'<{tag} class="language-python">touch a.txt</{tag}>'
    if tag == "code":
        example = f"<pre>{example}</pre>"
    assert check_text(example) == []


def test_indented_code_block_reports_command_on_original_line():
    from winreadme.checker import check_text

    text = "Run this:\n\n    touch a.txt\n"
    (finding,) = check_text(text)
    assert finding.line == 3
    assert finding.rule_id == "touch"
    assert finding.found == "touch a.txt"


def test_tab_and_mixed_indented_code_blocks_preserve_extra_indent():
    text = "# Setup\n\n\ttouch a.txt\n  \trm -rf dist\n\nDone.\n"
    (block,) = parse_blocks(text)
    assert block.language == ""
    assert block.headings == ((1, "Setup"),)
    assert block.follow_up == "Done."
    assert block.lines == [(3, "touch a.txt"), (4, "rm -rf dist")]

    python_text = "Example:\n\n    def greet():\n        return 1\n"
    (py_block,) = parse_blocks(python_text)
    assert py_block.lines == [(3, "def greet():"), (4, "    return 1")]


def test_indented_block_keeps_internal_blank_lines_only():
    text = "Run:\n\n    touch a.txt\n\n    touch b.txt\n\nNext.\n"
    (block,) = parse_blocks(text)
    assert block.lines == [(3, "touch a.txt"), (4, ""), (5, "touch b.txt")]
    assert (block.lead_in, block.follow_up) == ("Run:", "Next.")


def test_indented_text_without_blank_line_does_not_start_a_block():
    text = "Run this\n    touch a.txt\n"
    assert parse_blocks(text) == []


@pytest.mark.parametrize(
    "text",
    [
        "- First step\n\n    touch a.txt\n",
        "10. First step\n\n    touch a.txt\n",
        "- First step\n    - Nested step\n\n        touch a.txt\n",
        "- First step\n\n  ```bash\n  ls\n  ```\n\n    touch a.txt\n",
        "    - touch a.txt\n",
        "Run this:\n\n   touch a.txt\n",
        "Run this:\n\n    \n\nNext.\n",
    ],
)
def test_indented_text_in_lists_or_under_four_spaces_is_not_a_code_block(text):
    from winreadme.checker import check_text

    assert check_text(text) == []


def test_indented_block_after_list_ends_is_checked():
    from winreadme.checker import check_text

    text = "- First step\n\nRun this:\n\n    touch a.txt\n"
    (finding,) = check_text(text)
    assert finding.line == 5
    assert finding.found == "touch a.txt"


def test_indented_non_shell_and_quoted_indented_blocks():
    from winreadme.checker import check_text

    assert check_text("Example:\n\n    def greet():\n        return 1\n") == []
    assert check_text("Example:\n\n    ```bash\n    touch a.txt\n    ```\n") == []
    assert check_text("Example:\n\n    echo \"touch a.txt\"\n") == []

    quoted = "> Run this:\n>\n>     touch a.txt\n\nAfter.\n"
    (block,) = parse_blocks(quoted)
    assert block.lines == [(3, "touch a.txt")]
    assert (block.lead_in, block.follow_up) == ("Run this:", "After.")
    (finding,) = check_text(quoted)
    assert finding.line == 3
    assert finding.rule_id == "touch"

    unquoted_after_list = "> - Item\n\n    touch a.txt\n"
    (finding,) = check_text(unquoted_after_list)
    assert finding.line == 3
    assert finding.found == "touch a.txt"


def test_indented_block_respects_ignore_directive_and_unix_heading():
    from winreadme.checker import check_text

    ignored = "Run this:\n<!-- winreadme: ignore touch -->\n\n    touch a.txt\n"
    assert check_text(ignored) == []
    unix_only = "## macOS\n\n    touch a.txt\n"
    assert check_text(unix_only) == []
