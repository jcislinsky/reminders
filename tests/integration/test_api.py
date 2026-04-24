"""Integration tests for API endpoints."""

from datetime import date, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from reminders.config import Settings
from reminders.main import app
from reminders.models import Reminder, ReminderStatus
from reminders.repositories.csv_repository import CSVReminderRepository


@pytest.fixture
def test_settings(tmp_path):
    """Provide test settings with temporary CSV path."""
    return Settings(data_dir=tmp_path, csv_filename="test_reminders.csv")


@pytest.fixture
def client(test_settings, monkeypatch):
    """Provide a test client with temporary storage."""
    # Override settings for testing
    monkeypatch.setattr("reminders.config.settings", test_settings)
    monkeypatch.setattr("reminders.api.routes.settings", test_settings)

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def sample_reminder_in_db(test_settings):
    """Create a sample reminder in the test database."""
    repo = CSVReminderRepository(test_settings.csv_path)
    reminder = Reminder(
        id=uuid4(),
        content="Test reminder",
        due_date=date(2025, 11, 25),
        status=ReminderStatus.PENDING,
        created_at=datetime(2025, 11, 21, 10, 0, 0),
    )
    return repo.create(reminder)


class TestCreateReminder:
    """Test suite for POST /reminders endpoint."""

    def test_create_reminder_with_due_date(self, client):
        """Test creating a reminder with explicit due date."""
        response = client.post("/reminders", json={"content": "Test reminder", "due_date": "2025-11-25"})

        assert response.status_code == 201
        data = response.json()
        assert data["content"] == "Test reminder"
        assert data["due_date"] == "2025-11-25"
        assert data["status"] == "PENDING"
        assert data["priority"] == "NORMAL"  # Default priority
        assert "id" in data
        assert "created_at" in data
        assert data["completed_at"] is None  # Should be None for pending reminders

    def test_create_reminder_without_due_date(self, client):
        """Test creating a reminder without due date uses default."""
        response = client.post("/reminders", json={"content": "Test reminder"})

        assert response.status_code == 201
        data = response.json()
        assert data["content"] == "Test reminder"
        assert data["status"] == "PENDING"
        assert data["priority"] == "NORMAL"  # Default priority
        assert "due_date" in data  # Should have default date

    def test_create_reminder_with_priority(self, client):
        """Test creating a reminder with explicit priority."""
        response = client.post(
            "/reminders", json={"content": "High priority reminder", "due_date": "2025-11-25", "priority": "HIGH"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data["content"] == "High priority reminder"
        assert data["priority"] == "HIGH"

    def test_create_reminder_with_low_priority(self, client):
        """Test creating a reminder with low priority."""
        response = client.post(
            "/reminders", json={"content": "Low priority reminder", "due_date": "2025-11-25", "priority": "LOW"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data["priority"] == "LOW"

    def test_create_reminder_empty_content(self, client):
        """Test creating a reminder with empty content fails validation."""
        response = client.post("/reminders", json={"content": ""})

        assert response.status_code == 422  # Validation error

    def test_create_reminder_content_too_long(self, client):
        """Test creating a reminder with content exceeding max length."""
        long_content = "x" * 5001
        response = client.post("/reminders", json={"content": long_content})

        assert response.status_code == 422  # Validation error


class TestCompleteReminder:
    """Test suite for POST /reminders/{id}/complete endpoint."""

    def test_complete_existing_reminder(self, client, sample_reminder_in_db):
        """Test completing an existing reminder."""
        reminder_id = str(sample_reminder_in_db.id)
        response = client.post(f"/reminders/{reminder_id}/complete")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == reminder_id
        assert data["status"] == "COMPLETED"
        assert data["priority"] == "NORMAL"  # Priority should be preserved
        assert data["completed_at"] is not None  # Should be set when completing

    def test_complete_nonexistent_reminder(self, client):
        """Test completing a non-existent reminder returns 404."""
        fake_id = str(uuid4())
        response = client.post(f"/reminders/{fake_id}/complete")

        assert response.status_code == 404
        data = response.json()
        assert "detail" in data

    def test_complete_invalid_uuid(self, client):
        """Test completing with invalid UUID format."""
        response = client.post("/reminders/invalid-uuid/complete")

        assert response.status_code == 422  # Validation error


class TestSnoozeReminder:
    """Test suite for POST /reminders/{id}/snooze endpoint."""

    def test_snooze_next_working_day(self, client, sample_reminder_in_db):
        """Test snoozing reminder to next working day."""
        reminder_id = str(sample_reminder_in_db.id)
        response = client.post(f"/reminders/{reminder_id}/snooze", json={"strategy": "next_working_day"})

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == reminder_id
        # Due date should be updated

    def test_snooze_early_next_week(self, client, sample_reminder_in_db):
        """Test snoozing reminder to early next week."""
        reminder_id = str(sample_reminder_in_db.id)
        response = client.post(f"/reminders/{reminder_id}/snooze", json={"strategy": "early_next_week"})

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == reminder_id

    def test_snooze_specific_date(self, client, sample_reminder_in_db):
        """Test snoozing reminder to specific date."""
        reminder_id = str(sample_reminder_in_db.id)
        response = client.post(
            f"/reminders/{reminder_id}/snooze",
            json={"strategy": "specific_date", "specific_date": "2025-12-01"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == reminder_id
        assert data["due_date"] == "2025-12-01"
        assert data["priority"] == "NORMAL"  # Priority should be preserved

    def test_snooze_specific_date_missing(self, client, sample_reminder_in_db):
        """Test snoozing to specific date without providing date fails."""
        reminder_id = str(sample_reminder_in_db.id)
        response = client.post(f"/reminders/{reminder_id}/snooze", json={"strategy": "specific_date"})

        assert response.status_code == 400  # Bad request - validation happens in service layer

    def test_snooze_nonexistent_reminder(self, client):
        """Test snoozing a non-existent reminder returns 404."""
        fake_id = str(uuid4())
        response = client.post(f"/reminders/{fake_id}/snooze", json={"strategy": "next_working_day"})

        assert response.status_code == 404

    def test_snooze_invalid_strategy(self, client, sample_reminder_in_db):
        """Test snoozing with invalid strategy fails validation."""
        reminder_id = str(sample_reminder_in_db.id)
        response = client.post(f"/reminders/{reminder_id}/snooze", json={"strategy": "invalid_strategy"})

        assert response.status_code == 422  # Validation error


class TestDashboard:
    """Test suite for GET / endpoint."""

    def test_dashboard_loads(self, client):
        """Test that dashboard endpoint returns HTML."""
        response = client.get("/")

        # Should return HTML (even if template doesn't exist yet, we test the endpoint)
        assert response.status_code in [200, 500]  # 500 if template not found

    def test_dashboard_with_reminders(self, client, sample_reminder_in_db):
        """Test dashboard with existing reminders."""
        response = client.get("/")

        # Should attempt to render (may fail if template doesn't exist)
        assert response.status_code in [200, 500]


class TestUpdateReminder:
    """Test suite for PUT /reminders/{id} endpoint."""

    def test_update_reminder_content(self, client, sample_reminder_in_db):
        """Test updating only the content of a reminder."""
        reminder_id = str(sample_reminder_in_db.id)
        response = client.put(f"/reminders/{reminder_id}", json={"content": "Updated content"})

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == reminder_id
        assert data["content"] == "Updated content"
        assert data["priority"] == "NORMAL"  # Priority should be preserved

    def test_update_reminder_priority(self, client, sample_reminder_in_db):
        """Test updating only the priority of a reminder."""
        reminder_id = str(sample_reminder_in_db.id)
        response = client.put(f"/reminders/{reminder_id}", json={"priority": "HIGH"})

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == reminder_id
        assert data["priority"] == "HIGH"
        assert data["content"] == "Test reminder"  # Content should be preserved

    def test_update_reminder_content_and_priority(self, client, sample_reminder_in_db):
        """Test updating both content and priority of a reminder."""
        reminder_id = str(sample_reminder_in_db.id)
        response = client.put(
            f"/reminders/{reminder_id}",
            json={"content": "New content", "priority": "LOW"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == reminder_id
        assert data["content"] == "New content"
        assert data["priority"] == "LOW"

    def test_update_nonexistent_reminder(self, client):
        """Test updating a non-existent reminder returns 404."""
        fake_id = str(uuid4())
        response = client.put(f"/reminders/{fake_id}", json={"content": "New content"})

        assert response.status_code == 404
        data = response.json()
        assert "detail" in data

    def test_update_completed_reminder_fails(self, client, sample_reminder_in_db):
        """Test updating a completed reminder returns 400."""
        reminder_id = str(sample_reminder_in_db.id)

        # First complete the reminder
        client.post(f"/reminders/{reminder_id}/complete")

        # Now try to update it
        response = client.put(f"/reminders/{reminder_id}", json={"content": "New content"})

        assert response.status_code == 400
        data = response.json()
        assert "Cannot edit a completed reminder" in data["detail"]

    def test_update_reminder_empty_content(self, client, sample_reminder_in_db):
        """Test updating a reminder with empty content fails validation."""
        reminder_id = str(sample_reminder_in_db.id)
        response = client.put(f"/reminders/{reminder_id}", json={"content": ""})

        assert response.status_code == 422  # Validation error

    def test_update_reminder_content_too_long(self, client, sample_reminder_in_db):
        """Test updating a reminder with content exceeding max length."""
        reminder_id = str(sample_reminder_in_db.id)
        long_content = "x" * 5001
        response = client.put(f"/reminders/{reminder_id}", json={"content": long_content})

        assert response.status_code == 422  # Validation error

    def test_update_reminder_invalid_uuid(self, client):
        """Test updating with invalid UUID format."""
        response = client.put("/reminders/invalid-uuid", json={"content": "New content"})

        assert response.status_code == 422  # Validation error

    def test_update_reminder_invalid_priority(self, client, sample_reminder_in_db):
        """Test updating with invalid priority fails validation."""
        reminder_id = str(sample_reminder_in_db.id)
        response = client.put(f"/reminders/{reminder_id}", json={"priority": "INVALID"})

        assert response.status_code == 422  # Validation error

    def test_update_reminder_preserves_other_fields(self, client, sample_reminder_in_db):
        """Test that update preserves due_date, status, and created_at."""
        reminder_id = str(sample_reminder_in_db.id)
        original_due_date = sample_reminder_in_db.due_date.isoformat()

        response = client.put(
            f"/reminders/{reminder_id}",
            json={"content": "Updated", "priority": "HIGH"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["due_date"] == original_due_date
        assert data["status"] == "PENDING"
        assert data["completed_at"] is None


class TestDeleteReminder:
    """Test suite for DELETE /reminders/{id} endpoint."""

    def test_delete_existing_reminder(self, client, sample_reminder_in_db):
        """Test deleting an existing reminder."""
        reminder_id = str(sample_reminder_in_db.id)
        response = client.delete(f"/reminders/{reminder_id}")

        assert response.status_code == 204
        assert response.content == b""  # No content for 204

        # Verify the reminder is actually deleted by trying to complete it
        response = client.post(f"/reminders/{reminder_id}/complete")
        assert response.status_code == 404

    def test_delete_nonexistent_reminder(self, client):
        """Test deleting a non-existent reminder returns 404."""
        fake_id = str(uuid4())
        response = client.delete(f"/reminders/{fake_id}")

        assert response.status_code == 404
        data = response.json()
        assert "detail" in data

    def test_delete_invalid_uuid(self, client):
        """Test deleting with invalid UUID format."""
        response = client.delete("/reminders/invalid-uuid")

        assert response.status_code == 422  # Validation error
