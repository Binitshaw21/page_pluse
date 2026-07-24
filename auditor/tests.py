from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model  # type: ignore
from django.test import Client, TestCase  # type: ignore

from auditor.models import AuditHistory

try:
    import requests  # type: ignore
except ImportError:
    requests = None  # type: ignore
    Mock()  # Fallback for testing


class AuditApiTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.url = "/api/audit"
        
        # Create and log in a test user since our API requires authentication
        User = get_user_model()
        self.user = User.objects.create_user(username="testuser", password="securepassword123")
        self.client.login(username="testuser", password="securepassword123")

    @patch("auditor.views.requests.get")
    def test_happy_path(self, mock_get):
        # Mock a successful HTML response from an external server
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.headers = {"Content-Type": "text/html; charset=utf-8"}
        mock_response.content = b"""
            <html>
                <head>
                    <title>Test Page Title</title>
                    <meta name="description" content="This is a test meta description.">
                </head>
                <body>
                    <h1>First Heading</h1>
                    <h1>Second Heading</h1>
                    <img src="image1.jpg" alt="Valid alt text">
                    <img src="image2.jpg"> <!-- Missing alt text -->
                    <p>This page has exactly eight words in total.</p>
                </body>
            </html>
        """
        mock_get.return_value = mock_response

        # Call our protected API endpoint
        response = self.client.get(self.url, {"url": "https://example.com"})
        self.assertEqual(response.status_code, 200)
        data = response.json()

        # Verify all DOM parsing logic
        self.assertEqual(data["http_status"], 200)
        self.assertEqual(data["title"], "Test Page Title")
        self.assertEqual(data["meta_description"], "This is a test meta description.")
        self.assertEqual(data["h1_count"], 2)
        self.assertEqual(data["images_missing_alt"], 1)
        self.assertEqual(data["approximate_word_count"], 15)

        # Verify that the audit was automatically saved to the database history!
        self.assertEqual(AuditHistory.objects.count(), 1)
        self.assertEqual(AuditHistory.objects.first().user, self.user)

    @patch("auditor.views.requests.get")
    def test_timeout_failure(self, mock_get):
        mock_get.side_effect = requests.exceptions.Timeout
        response = self.client.get(self.url, {"url": "https://timeout-site.com"})
        data = response.json()
        self.assertIn("error", data)
        self.assertEqual(data["error"], "The request timed out.")

    @patch("auditor.views.requests.get")
    def test_non_html_failure(self, mock_get):
        mock_response = Mock()
        mock_response.headers = {"Content-Type": "application/pdf"}
        mock_get.return_value = mock_response
        response = self.client.get(self.url, {"url": "https://example.com/doc.pdf"})
        data = response.json()
        self.assertIn("error", data)
        self.assertEqual(data["error"], "Invalid response: Not an HTML page.")

    def test_unauthenticated_access_blocked(self):
        # Log out the client and try to hit the API directly
        self.client.logout()
        response = self.client.get(self.url, {"url": "https://example.com"})
        # Should redirect (302) to the login screen
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith("/login/"))