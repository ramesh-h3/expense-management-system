from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse


User = get_user_model()


class AuthenticationTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestOnly!9274'
        )

    def test_user_registration(self):

        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'newuser',
                'email': 'new@example.com',
                'password1': 'Practice!8492',
                'password2': 'Practice!8492'
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            User.objects.filter(
                username='newuser'
            ).exists()
        )

    def test_password_hashing(self):

        self.assertNotEqual(
            self.user.password,
            'TestOnly!9274'
        )

        self.assertTrue(
            self.user.check_password('TestOnly!9274')
        )

    def test_valid_login(self):

        response = self.client.post(
            reverse('accounts:login'),
            {
                'username': 'testuser',
                'password': 'TestOnly!9274'
            }
        )

        self.assertRedirects(
            response,
            reverse('home')
        )

    def test_invalid_login(self):

        response = self.client.post(
            reverse('accounts:login'),
            {
                'username': 'testuser',
                'password': 'incorrect-password'
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertNotIn(
            '_auth_user_id',
            self.client.session
        )

    def test_logout(self):

        self.client.force_login(self.user)

        response = self.client.post(
            reverse('accounts:logout')
        )

        self.assertRedirects(
            response,
            reverse('accounts:login')
        )

        self.assertNotIn(
            '_auth_user_id',
            self.client.session
        )

    def test_dashboard_requires_login(self):

        response = self.client.get(
            reverse('home')
        )

        self.assertRedirects(
            response,
            reverse('accounts:login') + '?next=/'
        )