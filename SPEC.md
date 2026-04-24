# Reminders Application Specification

## Overview
A "Follow-up Sentinel" tool designed to capture text or links to revisit later. The goal is to prevent mental clutter by allowing the user to "set and forget" items until a specific date, at which point they appear in a morning dashboard for action (complete or snooze).

## Core Workflow
1.  **Capture:** User adds a note/link via Web UI, API, or CLI.
2.  **Wait:** Item remains hidden/dormant until its "Due Date."
3.  **Review:** On the Due Date, the item appears in the "Due Today" list.
4.  **Action:** User either **Completes** the item or **Snoozes** it to a future date.

## Functional Requirements

### 1. Capture (Input)
-   **Interfaces:**
    -   **Web UI:** Form with clear visual hierarchy:
        -   **Primary field:** "What do you need to remember?" (content textarea).
        -   **Quick-add date chips:** One-click buttons for common due dates (Today, Tomorrow, Early Next Week, Mid Next Week, End of Next Week).
        -   **Optional controls row:** Due Date picker and Priority segmented control (Low | Normal | High) displayed side-by-side in a compact layout.
        -   **Submit button:** Right-aligned "Add Reminder" button.
    -   **API:** REST endpoint to accept POST requests (for CLI, Shortcuts, AI agents).
-   **Fields:**
    -   `content`: String (Text or URL). Required.
    -   `due_date`: Date (YYYY-MM-DD). Pre-populated with default.
    -   `priority`: Enum (LOW, NORMAL, HIGH). Default: NORMAL.
-   **Defaults:**
    -   Due date defaults to **"Early Next Week"** (next Monday) and is pre-populated in the date picker.
    -   Priority defaults to **NORMAL** (pre-selected in segmented control).
-   **UX Improvements:**
    -   Priority uses segmented buttons instead of dropdown for faster selection.
    -   Optional controls are visually de-emphasized (smaller labels, compact sizing).
    -   Active chip state provides visual feedback for selected quick-add option.

### 2. Dashboard (Consumption)
-   **Layout:**
    -   **Create New Reminder form** at the top with improved UX (see section 1).
    -   **Actionable Items section** below the form.
    -   **Upcoming Reminders section** at the bottom.
-   **View:** A web page (`/`) showing:
    -   **Actionable Items:** Items where `due_date <= today` AND `status != completed`.
    -   **Future Outlook:** 
    -   **Calendar View:** Visual calendar grid showing the current week plus the next 2 weeks. Each day displays the date number and colored dots representing reminders (red = HIGH, blue = NORMAL, gray = LOW priority, light green = COMPLETED). Today is highlighted, past days are dimmed. **Overdue aggregation:** Pending reminders with a due date before today are counted in today's cell, so the calendar reflects the total actionable items for today (overdue + due today).
    -   **This Week:** Daily breakdown of remaining days in the current week (Tuesday, Wednesday, ...).
    -   **Future Weeks:** Weekly breakdown of upcoming reminders (e.g., "Week of Feb 9", etc.).
-   **Grouping (Actionable):**
    -   **Overdue:** Items from past dates.
    -   **Today:** Items due exactly today.
-   **Sorting:** Within each group, items are sorted by priority (HIGH first, then NORMAL, then LOW).
-   **Priority Display:** Priority is shown visually next to the reminder content:
    -   **HIGH:** Red indicator displayed prominently.
    -   **NORMAL:** No indicator (clean default appearance).
    -   **LOW:** Gray/muted indicator.
-   **Actions per Item:**
    -   [Mark Complete]
    -   [Snooze] (Dropdown with preset strategies matching the create form quick-add options).
    -   [Edit] (Opens a modal to modify content and priority).
    -   [Delete] (Icon-only button, permanently removes the reminder with confirmation).
-   **Text Formatting:**
    -   **Checkbox Syntax:** Markdown-style checkboxes are rendered as unicode symbols:
        -   `[ ]` → ☐ (empty checkbox)
        -   `[x]` or `[X]` → ☑ (checked checkbox)
    -   **Multi-line Content:** Line breaks in reminder content are preserved and displayed correctly.
-   **URL Handling:**
    -   URLs in reminder content are automatically converted to clickable links.
    -   Links open in a new tab with appropriate security attributes.
    -   **Display Labels:** Long URLs are displayed with shortened, user-friendly labels:
        -   **Jira/Atlassian Issues:** Shows ticket ID (e.g., "TECH-800", "CE-50848").
        -   **Confluence Pages:** Shows space code and page title (e.g., "CE: AI-powered Corrigo Translation").
        -   **MS Teams Messages:** Shows team and channel name (e.g., "Teams: Corrigo Mobile / General"). Chat links show "Teams Message".
        -   **ServiceNow Tickets:** Shows "ServiceNow Ticket".
        -   **Generic URLs:** Truncated to ~50 characters with domain and path.
    -   Full URL is available via tooltip on hover.

### 3. Search
-   **Location:** Search bar placed between the Create New Reminder form and the Calendar view.
-   **Mechanism:** Server-side search via `GET /?q=<query>`. Bookmarkable and back-button friendly.
-   **Matching:** Case-insensitive substring match on the `content` field.
-   **When query is empty or absent:** Normal dashboard behavior (no change).
-   **When query has a value:**
    -   All sections (Overdue, Today, This Week days, Future Weeks) are filtered to only show reminders whose `content` contains the query.
    -   An additional **Completed** section appears at the bottom with matching completed reminders (sorted by `completed_at` descending).
    -   The Calendar view is hidden (dots lose meaning when filtered).
    -   A results header shows: "Showing N results for 'query'" with a "Clear" link.
    -   Empty sections are hidden as usual.
    -   If no matches at all, show "No reminders found matching 'query'".
-   **Keyboard shortcut:** Pressing `/` focuses the search input (when not already in an input field).

### 4. Snooze Logic (Rescheduling)
The user can move a due item to a future date using these presets:
1.  **Next Working Day:**
    -   If Friday/Saturday -> Monday.
    -   Else -> Tomorrow.
2.  **Early Next Week:** The coming Monday.
3.  **Mid Next Week:** The coming Wednesday.
4.  **End of Next Week:** The coming Friday.
5.  **Specific Date:** Date picker input.
    -   **Interaction rule:** Snooze menu must stay open while interacting with the date picker.

### 5. Storage
-   **Backend:** Local CSV file (`reminders.csv`).
-   **Schema:**
    -   `id`: UUID string.
    -   `content`: String.
    -   `due_date`: Date (ISO 8601).
    -   `priority`: Enum (LOW, NORMAL, HIGH).
    -   `status`: Enum (PENDING, COMPLETED).
    -   `created_at`: Timestamp.
    -   `completed_at`: Timestamp (nullable, set when status changes to COMPLETED).

## Technical Architecture
-   **Language:** Python 3.x
-   **Framework:** FastAPI (for API and serving simple HTML).
-   **Storage:** `csv` module (standard library).
-   **UI:** Jinja2 templates (server-side rendering) + Basic CSS.
-   **Deployment:** Localhost on port **8001** (configurable) to avoid conflicts.

### 6. Edit (Modification)
-   **Trigger:** User clicks [Edit] button on a reminder item.
-   **UI:** Modal dialog with:
    -   **Content textarea:** Pre-populated with current content.
    -   **Priority segmented control:** Pre-selected with current priority (Low | Normal | High).
    -   **Save button:** Submits changes via API.
    -   **Cancel button:** Closes modal without changes.
-   **Behavior:**
    -   Only pending reminders can be edited.
    -   After successful edit, the reminder item updates in place without page reload.

## API Endpoints (Draft)
-   `GET /`: Render Dashboard. Accepts optional `?q=<query>` parameter for search.
-   `POST /reminders`: Create new reminder.
-   `PUT /reminders/{id}`: Update reminder content and/or priority.
-   `POST /reminders/{id}/complete`: Mark as completed.
-   `POST /reminders/{id}/snooze`: Update due date based on strategy or specific date.
-   `DELETE /reminders/{id}`: Delete reminder permanently.

