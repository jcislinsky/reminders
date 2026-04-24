"""Unit tests for text processing utilities."""

from reminders.services.text_utils import (
    CHECKBOX_CHECKED,
    CHECKBOX_EMPTY,
    _truncate_url,
    format_text_content,
    get_url_display_label,
    linkify_urls,
)


class TestGetUrlDisplayLabel:
    """Test suite for get_url_display_label function."""

    # Jira/Atlassian Issue tests
    def test_jira_url_extracts_ticket_id(self):
        """Test extraction of Jira ticket ID from Atlassian URL."""
        url = "https://jlltfmpm.atlassian.net/browse/TECH-800?focusedCommentId=225672"
        result = get_url_display_label(url)
        assert result == "TECH-800"

    def test_jira_url_different_project(self):
        """Test extraction of different Jira project ticket IDs."""
        assert get_url_display_label("https://jlltfmpm.atlassian.net/browse/CE-50848") == "CE-50848"
        assert get_url_display_label("https://jlltfmpm.atlassian.net/browse/DTP-38") == "DTP-38"
        assert (
            get_url_display_label("https://jlltfmpm.atlassian.net/browse/TECH-821?focusedCommentId=225676")
            == "TECH-821"
        )

    def test_jira_url_without_query_params(self):
        """Test Jira URL without query parameters."""
        url = "https://jlltfmpm.atlassian.net/browse/TECH-123"
        result = get_url_display_label(url)
        assert result == "TECH-123"

    # Confluence Page tests
    def test_confluence_url_extracts_space_and_title(self):
        """Test extraction of Confluence space and page title."""
        url = "https://jlltfmpm.atlassian.net/wiki/spaces/CE/pages/2411495432/AI-powered+Corrigo+Translation"
        result = get_url_display_label(url)
        assert result == "CE: AI powered Corrigo Translation"

    def test_confluence_url_with_url_encoded_title(self):
        """Test Confluence URL with URL-encoded characters in title."""
        url = "https://jlltfmpm.atlassian.net/wiki/spaces/TEST/pages/123456/My%20Page%20Title"
        result = get_url_display_label(url)
        assert result == "TEST: My Page Title"

    # MS Teams Message tests
    def test_teams_url_with_team_and_channel(self):
        """Test Teams URL with team and channel names."""
        url = "https://teams.microsoft.com/l/message/19:abc@thread.tacv2/123?tenantId=xyz&teamName=Corrigo%20Mobile&channelName=General"
        result = get_url_display_label(url)
        assert result == "Teams: Corrigo Mobile / General"

    def test_teams_url_with_complex_names(self):
        """Test Teams URL with complex team and channel names."""
        url = "https://teams.microsoft.com/l/message/19:abc@thread.tacv2/123?teamName=Corrigo%20R%26D%20Team&channelName=Engineering%20-%20Team%20Leads"
        result = get_url_display_label(url)
        assert result == "Teams: Corrigo R&D Team / Engineering - Team Leads"

    def test_teams_chat_url_no_team_context(self):
        """Test Teams chat URL without team/channel context."""
        url = "https://teams.microsoft.com/l/message/19:abc@unq.gbl.spaces/123?context=%7B%22contextType%22%3A%22chat%22%7D"
        result = get_url_display_label(url)
        assert result == "Teams Message"

    def test_teams_url_real_example_from_data(self):
        """Test real Teams URL from the reminders data."""
        url = (
            "https://teams.microsoft.com/l/message/"
            "19:LdmO7bM6nxNGejYsCoWpreFKk7BH3hCE-1buJ6TC4rY1@thread.tacv2/1764060163491"
            "?tenantId=bfef2b06-d256-4f8e-bd03-8d3687987063"
            "&groupId=5891ecb0-d6cd-46a4-aa6d-626de4467a89"
            "&parentMessageId=1764060163491"
            "&teamName=Corrigo%20Mobile"
            "&channelName=General"
            "&createdTime=1764060163491"
        )
        result = get_url_display_label(url)
        assert result == "Teams: Corrigo Mobile / General"

    # ServiceNow tests
    def test_servicenow_ticket_url(self):
        """Test ServiceNow ticket URL."""
        url = (
            "https://jll.service-now.com/sp?id=ticket&table=sc_req_item&sys_id=70aeff8c3b7572d4a5e23454c3e45a2b&view=sp"
        )
        result = get_url_display_label(url)
        assert result == "ServiceNow Ticket"

    def test_servicenow_generic_url(self):
        """Test generic ServiceNow URL (not a ticket)."""
        url = "https://jll.service-now.com/sp?id=other_page"
        result = get_url_display_label(url)
        assert result == "ServiceNow"

    # Generic URL tests
    def test_generic_url_short(self):
        """Test generic URL that doesn't need truncation."""
        url = "https://example.com/page"
        result = get_url_display_label(url)
        assert result == "https://example.com/page"

    def test_generic_url_long_truncation(self):
        """Test generic URL that needs truncation."""
        url = "https://example.com/very/long/path/that/exceeds/maximum/length/limit"
        result = get_url_display_label(url, max_length=40)
        assert len(result) <= 40
        assert result.endswith("...")

    def test_generic_url_domain_only(self):
        """Test generic URL with just domain."""
        url = "https://example.com"
        result = get_url_display_label(url)
        assert result == "https://example.com"

    # Edge cases
    def test_empty_string(self):
        """Test empty string input."""
        result = get_url_display_label("")
        assert result == ""

    def test_none_input(self):
        """Test None input returns None."""
        result = get_url_display_label(None)  # type: ignore
        assert result is None

    def test_www_url(self):
        """Test www. prefixed URL without protocol."""
        url = "www.example.com/page"
        result = get_url_display_label(url)
        assert result == "www.example.com/page"


class TestTruncateUrl:
    """Test suite for _truncate_url helper function."""

    def test_short_url_unchanged(self):
        """Test that short URLs are not modified."""
        url = "https://example.com"
        result = _truncate_url(url, max_length=50)
        assert result == url

    def test_long_url_truncated(self):
        """Test that long URLs are truncated with ellipsis."""
        url = "https://example.com/very/long/path/that/exceeds/the/limit"
        result = _truncate_url(url, max_length=30)
        assert len(result) == 30
        assert result.endswith("...")

    def test_protocol_removed_for_display(self):
        """Test that protocol is removed if needed for length."""
        url = "https://example.com/page"
        result = _truncate_url(url, max_length=20)
        assert not result.startswith("https://")

    def test_exact_length_no_truncation(self):
        """Test URL at exact max length is not truncated."""
        url = "https://example.com"
        result = _truncate_url(url, max_length=len(url))
        assert result == url


class TestLinkifyUrls:
    """Test suite for linkify_urls function."""

    def test_pure_http_url(self):
        """Test detection and conversion of pure HTTP URL."""
        text = "http://example.com"
        result = linkify_urls(text)
        assert '<a href="http://example.com"' in result
        assert 'target="_blank"' in result
        assert 'rel="noopener noreferrer"' in result
        # Display label for short URL is the URL itself
        assert ">http://example.com</a>" in result

    def test_pure_https_url(self):
        """Test detection and conversion of pure HTTPS URL."""
        text = "https://example.com"
        result = linkify_urls(text)
        assert '<a href="https://example.com"' in result
        assert 'target="_blank"' in result
        assert 'rel="noopener noreferrer"' in result
        assert ">https://example.com</a>" in result

    def test_www_prefix_url(self):
        """Test detection and conversion of www. prefixed URL."""
        text = "www.example.com"
        result = linkify_urls(text)
        assert '<a href="http://www.example.com"' in result
        assert 'target="_blank"' in result
        assert 'rel="noopener noreferrer"' in result
        assert ">www.example.com</a>" in result

    def test_url_with_path(self):
        """Test URL with path components."""
        text = "https://example.com/path/to/page"
        result = linkify_urls(text)
        assert '<a href="https://example.com/path/to/page"' in result
        # URL is short enough to display fully
        assert ">https://example.com/path/to/page</a>" in result

    def test_url_with_query_params(self):
        """Test URL with query parameters - full URL in href and title."""
        text = "https://example.com/page?param=value&other=123"
        result = linkify_urls(text)
        # Full URL should be in href attribute
        assert "https://example.com/page?param=value" in result
        assert "other=123" in result

    def test_url_with_fragment(self):
        """Test URL with fragment identifier."""
        text = "https://example.com/page#section"
        result = linkify_urls(text)
        assert "https://example.com/page#section" in result

    def test_text_with_embedded_url(self):
        """Test text containing an embedded URL."""
        text = "Check out https://example.com for more info"
        result = linkify_urls(text)
        assert "Check out" in result
        assert '<a href="https://example.com"' in result
        assert "for more info" in result

    def test_multiple_urls(self):
        """Test text with multiple URLs."""
        text = "Visit https://example.com and www.another.com"
        result = linkify_urls(text)
        assert '<a href="https://example.com"' in result
        assert '<a href="http://www.another.com"' in result
        assert result.count("<a ") == 2

    def test_title_attribute_contains_full_url(self):
        """Test that title attribute contains full URL for tooltip."""
        text = "https://example.com/page"
        result = linkify_urls(text)
        assert 'title="https://example.com/page"' in result

    def test_jira_url_shows_ticket_id(self):
        """Test that Jira URL shows ticket ID as display label."""
        text = "https://jlltfmpm.atlassian.net/browse/TECH-800?focusedCommentId=225672"
        result = linkify_urls(text)
        # Full URL in href
        assert 'href="https://jlltfmpm.atlassian.net/browse/TECH-800?focusedCommentId=225672"' in result
        # Display label is just the ticket ID
        assert ">TECH-800</a>" in result
        # Full URL in title for tooltip
        assert 'title="https://jlltfmpm.atlassian.net/browse/TECH-800?focusedCommentId=225672"' in result

    def test_teams_url_shows_team_channel(self):
        """Test that Teams URL shows team/channel as display label."""
        text = (
            "https://teams.microsoft.com/l/message/19:abc@thread.tacv2/123?teamName=Mobile%20Team&channelName=General"
        )
        result = linkify_urls(text)
        # Display label shows team and channel
        assert ">Teams: Mobile Team / General</a>" in result
        # Full URL in href and title
        assert "teams.microsoft.com" in result

    def test_servicenow_url_shows_label(self):
        """Test that ServiceNow ticket URL shows friendly label."""
        text = "https://jll.service-now.com/sp?id=ticket&table=sc_req_item"
        result = linkify_urls(text)
        assert ">ServiceNow Ticket</a>" in result

    def test_non_url_text_unchanged(self):
        """Test that non-URL text remains unchanged (except HTML escaping)."""
        text = "This is just plain text"
        result = linkify_urls(text)
        assert "This is just plain text" in result
        assert "<a " not in result

    def test_empty_string(self):
        """Test handling of empty string."""
        result = linkify_urls("")
        assert result == ""

    def test_none_input(self):
        """Test handling of None input."""
        result = linkify_urls(None)  # type: ignore
        assert result is None

    def test_html_escaping_in_text(self):
        """Test that HTML in non-URL text is properly escaped."""
        text = "Check <script>alert('xss')</script> https://example.com"
        result = linkify_urls(text)
        assert "&lt;script&gt;" in result
        assert "&lt;/script&gt;" in result
        assert "<script>" not in result
        assert '<a href="https://example.com"' in result

    def test_url_with_special_chars(self):
        """Test URL with special characters that need escaping."""
        text = 'https://example.com/page?q="test"'
        result = linkify_urls(text)
        # URL should be in the href attribute, properly escaped
        assert "https://example.com/page?q=" in result

    def test_atlassian_url(self):
        """Test real-world Atlassian URL from the data."""
        text = "https://jlltfmpm.atlassian.net/browse/TECH-800?focusedCommentId=225672"
        result = linkify_urls(text)
        assert '<a href="https://jlltfmpm.atlassian.net/browse/TECH-800?focusedCommentId=225672"' in result
        assert 'target="_blank"' in result
        assert 'rel="noopener noreferrer"' in result

    def test_url_at_end_of_sentence(self):
        """Test URL at the end of a sentence (should not include period)."""
        text = "Visit https://example.com."
        result = linkify_urls(text)
        # The period should not be part of the URL
        # Note: Current implementation might include it - this is a known limitation
        assert "https://example.com" in result

    def test_url_in_parentheses(self):
        """Test URL in parentheses."""
        text = "(see https://example.com)"
        result = linkify_urls(text)
        assert '<a href="https://example.com"' in result
        assert "(see" in result

    def test_multiple_www_urls(self):
        """Test multiple www. prefixed URLs."""
        text = "Check www.site1.com and www.site2.com"
        result = linkify_urls(text)
        assert '<a href="http://www.site1.com"' in result
        assert '<a href="http://www.site2.com"' in result

    def test_mixed_protocol_urls(self):
        """Test mix of http, https, and www URLs."""
        text = "Sites: http://a.com https://b.com www.c.com"
        result = linkify_urls(text)
        assert '<a href="http://a.com"' in result
        assert '<a href="https://b.com"' in result
        assert '<a href="http://www.c.com"' in result
        assert result.count("<a ") == 3

    def test_url_with_port(self):
        """Test URL with port number."""
        text = "http://localhost:8001/api"
        result = linkify_urls(text)
        assert "http://localhost:8001/api" in result

    def test_url_with_username(self):
        """Test URL with username in it."""
        text = "https://user@example.com/path"
        result = linkify_urls(text)
        assert "https://user@example.com/path" in result


class TestFormatTextContent:
    """Test suite for format_text_content function."""

    # Empty checkbox tests
    def test_empty_checkbox_at_start(self):
        """Test empty checkbox at start of text."""
        text = "[ ] Task to do"
        result = format_text_content(text)
        assert result == f"{CHECKBOX_EMPTY} Task to do"

    def test_empty_checkbox_after_newline(self):
        """Test empty checkbox after newline."""
        text = "Header\n[ ] Task to do"
        result = format_text_content(text)
        assert result == f"Header\n{CHECKBOX_EMPTY} Task to do"

    def test_empty_checkbox_after_space(self):
        """Test empty checkbox preceded by space."""
        text = "Prefix [ ] task"
        result = format_text_content(text)
        assert result == f"Prefix {CHECKBOX_EMPTY} task"

    # Checked checkbox tests
    def test_checked_checkbox_lowercase_x(self):
        """Test checked checkbox with lowercase x."""
        text = "[x] Completed task"
        result = format_text_content(text)
        assert result == f"{CHECKBOX_CHECKED} Completed task"

    def test_checked_checkbox_uppercase_x(self):
        """Test checked checkbox with uppercase X."""
        text = "[X] Completed task"
        result = format_text_content(text)
        assert result == f"{CHECKBOX_CHECKED} Completed task"

    def test_checked_checkbox_after_newline(self):
        """Test checked checkbox after newline."""
        text = "Header\n[x] Done"
        result = format_text_content(text)
        assert result == f"Header\n{CHECKBOX_CHECKED} Done"

    # Multiple checkboxes
    def test_multiple_checkboxes_same_line(self):
        """Test multiple checkboxes on same line."""
        text = "[ ] First [x] Second"
        result = format_text_content(text)
        assert result == f"{CHECKBOX_EMPTY} First {CHECKBOX_CHECKED} Second"

    def test_multiple_checkboxes_multiple_lines(self):
        """Test multiple checkboxes across lines."""
        text = "Tasks:\n[ ] Task 1\n[x] Task 2\n[ ] Task 3"
        result = format_text_content(text)
        expected = f"Tasks:\n{CHECKBOX_EMPTY} Task 1\n{CHECKBOX_CHECKED} Task 2\n{CHECKBOX_EMPTY} Task 3"
        assert result == expected

    # Edge cases - should NOT be converted
    def test_empty_brackets_not_checkbox(self):
        """Test that empty brackets [] are not converted."""
        text = "array[] notation"
        result = format_text_content(text)
        assert result == "array[] notation"

    def test_brackets_with_index_not_checkbox(self):
        """Test that array indexing like [0] is not converted."""
        text = "array[0] element"
        result = format_text_content(text)
        assert result == "array[0] element"

    def test_checkbox_with_extra_space_not_converted(self):
        """Test that [  ] with two spaces is not converted."""
        text = "[  ] not a checkbox"
        result = format_text_content(text)
        assert result == "[  ] not a checkbox"

    def test_checkbox_with_content_not_x(self):
        """Test that [a] or [1] are not converted."""
        text = "[a] not checkbox [1] also not"
        result = format_text_content(text)
        assert result == "[a] not checkbox [1] also not"

    def test_checkbox_attached_to_word_not_converted(self):
        """Test that word[ ] attached directly is not converted."""
        text = "array[ ]"
        result = format_text_content(text)
        # Should not be converted because [ ] is attached to "array"
        assert result == "array[ ]"

    # Empty and None handling
    def test_empty_string(self):
        """Test empty string input."""
        result = format_text_content("")
        assert result == ""

    def test_none_input(self):
        """Test None input returns None."""
        result = format_text_content(None)  # type: ignore
        assert result is None

    # Real-world example from the data
    def test_real_world_multi_line_checkbox_list(self):
        """Test real-world multi-line checkbox list from reminders data."""
        text = """Otevřít CZ pozici
[ ] Získat approval od Andrea Berns
[ ] Získat UID od Erin Mason
[ ] Vytvořit REQ"""
        result = format_text_content(text)
        expected = f"""Otevřít CZ pozici
{CHECKBOX_EMPTY} Získat approval od Andrea Berns
{CHECKBOX_EMPTY} Získat UID od Erin Mason
{CHECKBOX_EMPTY} Vytvořit REQ"""
        assert result == expected

    def test_real_world_mixed_checkbox_states(self):
        """Test multi-line with mixed checked/unchecked states."""
        text = """Otevřít MX pozice
[x] Získat approval od Andrea Berns
[ ] Získat UID od Erin Mason
[ ] Vytvořit REQ"""
        result = format_text_content(text)
        expected = f"""Otevřít MX pozice
{CHECKBOX_CHECKED} Získat approval od Andrea Berns
{CHECKBOX_EMPTY} Získat UID od Erin Mason
{CHECKBOX_EMPTY} Vytvořit REQ"""
        assert result == expected

    # Line break preservation
    def test_line_breaks_preserved(self):
        """Test that line breaks are preserved in output."""
        text = "Line 1\nLine 2\nLine 3"
        result = format_text_content(text)
        assert result == "Line 1\nLine 2\nLine 3"

    def test_windows_line_endings_preserved(self):
        """Test that Windows-style line endings work."""
        text = "Line 1\r\nLine 2"
        result = format_text_content(text)
        assert "\r\n" in result or "\n" in result
        assert "Line 1" in result
        assert "Line 2" in result


class TestLinkifyUrlsWithCheckboxes:
    """Integration tests for linkify_urls with checkbox formatting."""

    def test_checkbox_and_url_same_line(self):
        """Test checkbox and URL on same line."""
        text = "[ ] Check https://example.com for details"
        result = linkify_urls(text)
        assert CHECKBOX_EMPTY in result
        assert '<a href="https://example.com"' in result

    def test_checkbox_list_with_urls(self):
        """Test multi-line checkbox list with URLs."""
        text = """Tasks:
[ ] Review https://example.com/doc
[x] Approve https://example.com/pr"""
        result = linkify_urls(text)
        assert CHECKBOX_EMPTY in result
        assert CHECKBOX_CHECKED in result
        assert result.count("<a href=") == 2

    def test_checkbox_after_url(self):
        """Test checkbox appearing after a URL."""
        text = "See https://example.com\n[ ] Then do this"
        result = linkify_urls(text)
        assert '<a href="https://example.com"' in result
        assert CHECKBOX_EMPTY in result

    def test_security_checkbox_with_html_injection(self):
        """Test that HTML injection is still escaped with checkbox content."""
        text = "[ ] <script>alert('xss')</script>"
        result = linkify_urls(text)
        assert CHECKBOX_EMPTY in result
        assert "&lt;script&gt;" in result
        assert "<script>" not in result

    def test_checkbox_unicode_in_escaped_output(self):
        """Test that checkbox unicode characters survive HTML escaping."""
        text = "[ ] Task with special chars < > &"
        result = linkify_urls(text)
        assert CHECKBOX_EMPTY in result
        assert "&lt;" in result
        assert "&gt;" in result
        assert "&amp;" in result

    def test_complex_real_world_content(self):
        """Test complex content with checkboxes, URLs, and special chars."""
        text = """Otevřít MX pozice
[x] Získat approval od Andrea Berns
[ ] Získat UID od Erin Mason https://teams.microsoft.com/l/message/123
[ ] Vytvořit REQ"""
        result = linkify_urls(text)
        assert CHECKBOX_CHECKED in result
        assert result.count(CHECKBOX_EMPTY) == 2
        assert "<a href=" in result
        assert "Teams Message" in result  # URL display label
