"""Text processing utilities for reminders content."""

import logging
import re
from html import escape, unescape
from urllib.parse import parse_qs, unquote, urlparse

logger = logging.getLogger(__name__)

# Unicode checkbox characters
CHECKBOX_EMPTY = "☐"  # U+2610 BALLOT BOX
CHECKBOX_CHECKED = "☑"  # U+2611 BALLOT BOX WITH CHECK


def format_text_content(text: str) -> str:
    """Format text content with checkbox conversion.

    Converts markdown-style checkbox syntax to unicode symbols:
    - [ ] → ☐ (empty checkbox U+2610)
    - [x] or [X] → ☑ (checked checkbox U+2611)

    The checkbox pattern must be at the start of a line or preceded by whitespace
    to avoid false positives like "array[0]".

    Args:
        text: Raw text content

    Returns:
        Formatted text with checkboxes converted to unicode symbols

    Examples:
        >>> format_text_content("[ ] Task one")
        '☐ Task one'

        >>> format_text_content("[x] Completed task")
        '☑ Completed task'

        >>> format_text_content("Line 1\\n[ ] Task")
        'Line 1\\n☐ Task'
    """
    if not text:
        return text

    # Pattern for unchecked checkbox: [ ]
    # Must be at start of string or preceded by newline/whitespace
    # Followed by space or end of line to avoid matching things like "[ ]x"
    unchecked_pattern = r"(^|(?<=\n)|(?<=\s))\[ \](?=\s|$)"
    result = re.sub(unchecked_pattern, rf"\1{CHECKBOX_EMPTY}", text)

    # Pattern for checked checkbox: [x] or [X]
    checked_pattern = r"(^|(?<=\n)|(?<=\s))\[[xX]\](?=\s|$)"
    result = re.sub(checked_pattern, rf"\1{CHECKBOX_CHECKED}", result)

    logger.debug(f"Formatted text content: converted checkboxes in text of length {len(text)}")

    return result


def get_url_display_label(url: str, max_length: int = 50) -> str:
    """Generate a user-friendly display label for a URL.

    Identifies known URL patterns (Jira, Teams, Confluence, ServiceNow)
    and extracts meaningful labels. Falls back to truncated domain/path
    for unknown URLs.

    Args:
        url: The URL to generate a label for
        max_length: Maximum length for generic URL truncation

    Returns:
        A shortened, human-readable label for the URL

    Examples:
        >>> get_url_display_label("https://jlltfmpm.atlassian.net/browse/TECH-800")
        'TECH-800'

        >>> get_url_display_label("https://teams.microsoft.com/l/message/...?teamName=Mobile&channelName=General")
        'Teams: Mobile / General'
    """
    if not url:
        return url

    try:
        # Ensure URL has protocol for parsing
        parse_url = url if url.startswith("http") else f"http://{url}"
        parsed = urlparse(parse_url)
        host = parsed.netloc.lower()
        path = parsed.path
        query = parsed.query

        # Jira/Atlassian Issue: atlassian.net/browse/{KEY}
        if "atlassian.net" in host and "/browse/" in path:
            # Extract ticket ID (e.g., TECH-800, CE-50848)
            match = re.search(r"/browse/([A-Z]+-\d+)", path)
            if match:
                logger.debug(f"Extracted Jira ticket ID: {match.group(1)} from {url}")
                return match.group(1)

        # Confluence Page: atlassian.net/wiki/spaces/{SPACE}/pages/{ID}/{TITLE}
        if "atlassian.net" in host and "/wiki/spaces/" in path:
            # Extract space and title
            match = re.search(r"/wiki/spaces/([^/]+)/pages/\d+/(.+?)(?:\?|$)", path)
            if match:
                space = match.group(1)
                title = unquote(match.group(2)).replace("+", " ").replace("-", " ")
                label = f"{space}: {title}"
                logger.debug(f"Extracted Confluence page: {label} from {url}")
                return label

        # MS Teams Message: teams.microsoft.com/l/message/...
        if "teams.microsoft.com" in host and "/l/message/" in path:
            query_params = parse_qs(query)
            team_name = query_params.get("teamName", [None])[0]
            channel_name = query_params.get("channelName", [None])[0]

            if team_name and channel_name:
                # Decode URL-encoded names
                team = unquote(team_name)
                channel = unquote(channel_name)
                label = f"Teams: {team} / {channel}"
                logger.debug(f"Extracted Teams message: {label} from {url}")
                return label
            else:
                # Chat message without team context
                logger.debug(f"Teams chat message (no team context): {url}")
                return "Teams Message"

        # ServiceNow Ticket: service-now.com/sp?id=ticket
        if "service-now.com" in host:
            query_params = parse_qs(query)
            if query_params.get("id") == ["ticket"]:
                logger.debug(f"Extracted ServiceNow ticket from {url}")
                return "ServiceNow Ticket"
            # Generic ServiceNow link
            logger.debug(f"Generic ServiceNow link: {url}")
            return "ServiceNow"

        # Generic URL: truncate to domain + path
        return _truncate_url(url, max_length)

    except Exception as e:
        logger.warning(f"Error parsing URL for display label: {url}, error: {e}")
        return _truncate_url(url, max_length)


def _truncate_url(url: str, max_length: int = 50) -> str:
    """Truncate a URL to a maximum length with ellipsis.

    Preserves the domain and as much of the path as possible.

    Args:
        url: The URL to truncate
        max_length: Maximum length of the result

    Returns:
        Truncated URL with ellipsis if needed
    """
    if len(url) <= max_length:
        return url

    # Remove protocol for display
    display_url = re.sub(r"^https?://", "", url)

    if len(display_url) <= max_length:
        return display_url

    # Truncate with ellipsis
    return display_url[: max_length - 3] + "..."


def linkify_urls(text: str) -> str:
    """Convert URLs in text to clickable HTML anchor tags with friendly display labels.

    Also formats text content by converting checkbox syntax to unicode symbols.

    Detects URLs with http://, https://, or www. prefixes and converts them
    to HTML anchor tags with user-friendly display labels and security attributes.

    Text formatting applied:
        - [ ] → ☐ (empty checkbox)
        - [x] or [X] → ☑ (checked checkbox)

    Args:
        text: Input text that may contain URLs and checkbox syntax

    Returns:
        HTML string with URLs converted to anchor tags and checkboxes formatted

    Security:
        - target="_blank": Opens links in new tab
        - rel="noopener noreferrer": Prevents window.opener access and referrer leaking
        - HTML escaping: Protects against XSS in non-URL content
        - title attribute: Shows full URL on hover for transparency

    Examples:
        >>> linkify_urls("Check https://jlltfmpm.atlassian.net/browse/TECH-800")
        'Check <a href="..." title="..." ...>TECH-800</a>'

        >>> linkify_urls("Visit www.example.com")
        'Visit <a href="http://www.example.com" title="..." ...>www.example.com</a>'

        >>> linkify_urls("[ ] Task to do")
        '☐ Task to do'
    """
    if not text:
        return text

    # Step 1: Format text content (convert checkboxes)
    # This must happen BEFORE HTML escaping so checkbox patterns are detected
    formatted_text = format_text_content(text)

    # URL regex pattern matching http://, https://, and www.
    # Matches URLs until whitespace or end of string
    # Excludes trailing punctuation like ), ., ,
    url_pattern = r"(https?://[^\s)]+|www\.[^\s)]+)"

    def replace_url(match: re.Match[str]) -> str:
        """Replace matched URL with HTML anchor tag with display label."""
        escaped_url = match.group(0)
        # Unescape HTML entities in URL (e.g., &amp; -> &) for proper parsing
        url = unescape(escaped_url)
        # Add protocol if missing (www. URLs)
        href = url if url.startswith("http") else f"http://{url}"
        # Generate user-friendly display label from the unescaped URL
        display_label = get_url_display_label(url)
        # Escape URL for HTML attribute safety
        escaped_href = escape(href, quote=True)
        escaped_label = escape(display_label)
        # Include title attribute for tooltip with full URL
        return f'<a href="{escaped_href}" title="{escaped_href}" target="_blank" rel="noopener noreferrer">{escaped_label}</a>'

    # Step 2: Escape all HTML in the text to prevent XSS
    escaped_text = escape(formatted_text)

    # Step 3: Replace URL patterns with anchor tags
    # Note: We work on escaped text, so URLs are also escaped
    # We need to handle escaped URLs in the pattern
    return re.sub(url_pattern, replace_url, escaped_text)
