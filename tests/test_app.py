import pytest
from fastapi.testclient import TestClient
from src.app import app, activities


class TestRootEndpoint:
    def test_root_redirects_to_index(self, client):
        """Test that root path redirects to /static/index.html"""
        response = client.get("/", follow_redirects=False)
        assert response.status_code == 307
        assert response.headers["location"] == "/static/index.html"


class TestGetActivities:
    def test_get_all_activities(self, client):
        """Test retrieving all activities"""
        response = client.get("/activities")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, dict)
        assert "Chess Club" in data
        assert "Programming Class" in data
        
    def test_activities_have_required_fields(self, client):
        """Test that each activity has required fields"""
        response = client.get("/activities")
        data = response.json()
        
        for activity_name, details in data.items():
            assert "description" in details
            assert "schedule" in details
            assert "max_participants" in details
            assert "participants" in details
            assert isinstance(details["participants"], list)


class TestSignupForActivity:
    def test_signup_new_participant(self, client):
        """Test signing up a new participant for an activity"""
        response = client.post(
            "/activities/Chess%20Club/signup?email=newstudent@mergington.edu",
            follow_redirects=False
        )
        assert response.status_code == 200
        data = response.json()
        assert "Signed up" in data["message"]
        assert "newstudent@mergington.edu" in data["message"]
        
    def test_signup_duplicate_participant_returns_error(self, client):
        """Test that signing up the same participant twice returns an error"""
        # First signup
        response1 = client.post(
            "/activities/Chess%20Club/signup?email=test@mergington.edu"
        )
        assert response1.status_code == 200
        
        # Attempt duplicate signup
        response2 = client.post(
            "/activities/Chess%20Club/signup?email=test@mergington.edu"
        )
        assert response2.status_code == 400
        data = response2.json()
        assert "already registered" in data["detail"]
        
    def test_signup_nonexistent_activity_returns_404(self, client):
        """Test signing up for a non-existent activity"""
        response = client.post(
            "/activities/NonexistentClub/signup?email=test@mergington.edu"
        )
        assert response.status_code == 404
        data = response.json()
        assert "not found" in data["detail"]
        
    def test_signup_updates_participants_list(self, client):
        """Test that signup actually adds participant to the activity"""
        email = "verification@mergington.edu"
        
        # Get initial participant count
        response1 = client.get("/activities")
        initial_count = len(response1.json()["Chess Club"]["participants"])
        
        # Sign up
        client.post(f"/activities/Chess%20Club/signup?email={email}")
        
        # Verify participant was added
        response2 = client.get("/activities")
        new_count = len(response2.json()["Chess Club"]["participants"])
        assert new_count == initial_count + 1
        assert email in response2.json()["Chess Club"]["participants"]


class TestRemoveParticipant:
    def test_remove_existing_participant(self, client):
        """Test removing a participant from an activity"""
        email = "michael@mergington.edu"
        
        # Verify participant exists
        response1 = client.get("/activities")
        assert email in response1.json()["Chess Club"]["participants"]
        
        # Remove participant
        response2 = client.delete(
            f"/activities/Chess%20Club/participants?email={email}"
        )
        assert response2.status_code == 200
        data = response2.json()
        assert "Removed" in data["message"]
        
    def test_remove_nonexistent_participant_returns_404(self, client):
        """Test removing a participant that doesn't exist"""
        response = client.delete(
            "/activities/Chess%20Club/participants?email=nonexistent@mergington.edu"
        )
        assert response.status_code == 404
        data = response.json()
        assert "not found" in data["detail"]
        
    def test_remove_from_nonexistent_activity_returns_404(self, client):
        """Test removing from a non-existent activity"""
        response = client.delete(
            "/activities/NonexistentClub/participants?email=test@mergington.edu"
        )
        assert response.status_code == 404
        
    def test_remove_updates_participants_list(self, client):
        """Test that remove actually removes participant from the activity"""
        # Add a new participant first so we can remove it reliably
        email = "remove-test@mergington.edu"
        
        # Sign up the participant
        client.post(f"/activities/Chess%20Club/signup?email={email}")
        
        # Get participant count after signup
        response1 = client.get("/activities")
        count_after_signup = len(response1.json()["Chess Club"]["participants"])
        assert email in response1.json()["Chess Club"]["participants"]
        
        # Remove participant
        client.delete(f"/activities/Chess%20Club/participants?email={email}")
        
        # Verify participant was removed
        response2 = client.get("/activities")
        count_after_removal = len(response2.json()["Chess Club"]["participants"])
        assert count_after_removal == count_after_signup - 1
        assert email not in response2.json()["Chess Club"]["participants"]


class TestEdgeCases:
    def test_activity_name_with_special_characters_encoded(self, client):
        """Test that activity names with spaces are properly encoded"""
        response = client.post(
            "/activities/Programming%20Class/signup?email=test@mergington.edu"
        )
        assert response.status_code == 200
        
    def test_email_with_special_characters_encoded(self, client):
        """Test that emails are properly encoded in requests"""
        response = client.post(
            "/activities/Chess%20Club/signup?email=test%2Bsuffix@mergington.edu"
        )
        assert response.status_code == 200
