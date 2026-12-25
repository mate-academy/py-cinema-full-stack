from datetime import datetime, timedelta, timezone
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db.utils import OperationalError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from cinema.models import CinemaHall, Movie, MovieSession, Order, Ticket

FRONTEND_ORIGIN = "http://localhost:5173"
SESSIONS_URL = reverse("cinema:moviesession-list")
ORDERS_URL = reverse("cinema:order-list")


class CorsTests(TestCase):
    def preflight(self, origin):
        return self.client.options(
            reverse("user:manage"),
            HTTP_ORIGIN=origin,
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="PATCH",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization,content-type",
        )

    def test_frontend_is_allowed(self):
        for origin in (FRONTEND_ORIGIN, "http://127.0.0.1:5173"):
            with self.subTest(origin=origin):
                res = self.preflight(origin)

                self.assertEqual(
                    res.headers["Access-Control-Allow-Origin"], origin
                )
                self.assertIn(
                    "authorization",
                    res.headers["Access-Control-Allow-Headers"],
                )

    def test_other_sites_are_not_allowed(self):
        res = self.preflight("https://example.com")

        self.assertNotIn("Access-Control-Allow-Origin", res.headers)


class TokenTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            "user@example.com", "test12345"
        )

    def test_refresh_returns_both_tokens(self):
        res = self.client.post(
            reverse("user:token_refresh"),
            {"refresh": str(RefreshToken.for_user(self.user))},
        )

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(set(res.data), {"access", "refresh"})

    def test_refresh_token_lives_longer_than_access_token(self):
        self.assertGreater(RefreshToken.lifetime, AccessToken.lifetime)


class CinemaTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            "admin@example.com", "test12345", is_staff=True
        )
        self.client.force_authenticate(self.user)
        self.movie = Movie.objects.create(
            title="Titanic", description="Ship", duration=194
        )
        self.hall = CinemaHall.objects.create(
            name="Blue", rows=5, seats_in_row=5
        )

    def create_session(self, hours=0):
        return MovieSession.objects.create(
            movie=self.movie,
            cinema_hall=self.hall,
            show_time=datetime(2030, 1, 1, 18, tzinfo=timezone.utc)
            + timedelta(hours=hours),
        )

    def test_show_time_is_returned_with_timezone(self):
        res = self.client.post(
            SESSIONS_URL,
            {
                "movie": self.movie.id,
                "cinema_hall": self.hall.id,
                "show_time": "2030-01-01T18:00:00.000Z",
            },
        )

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["show_time"], "2030-01-01T18:00:00Z")

    def test_lists_are_not_cached_between_requests(self):
        self.assertEqual(self.client.get(SESSIONS_URL).data, [])

        self.create_session()

        self.assertEqual(len(self.client.get(SESSIONS_URL).data), 1)

    def test_taken_seat_cannot_be_ordered_again(self):
        session = self.create_session()
        payload = {
            "tickets": [{"row": 1, "seat": 1, "movie_session": session.id}]
        }

        first = self.client.post(ORDERS_URL, payload, format="json")
        second = self.client.post(ORDERS_URL, payload, format="json")

        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Order.objects.count(), 1)

    def test_number_of_queries_does_not_grow_with_orders(self):
        def add_order(hours):
            order = Order.objects.create(user=self.user)
            Ticket.objects.create(
                movie_session=self.create_session(hours),
                order=order,
                row=1,
                seat=1,
            )

        for hours in range(3):
            add_order(hours)

        # count, orders, tickets, sessions, movies, halls
        with self.assertNumQueries(6):
            res = self.client.get(ORDERS_URL)

        self.assertEqual(res.data["count"], 3)


class WaitForDbTests(SimpleTestCase):
    @patch("cinema.management.commands.wait_for_db.time.sleep")
    @patch("cinema.management.commands.wait_for_db.connections")
    def test_waits_until_database_is_ready(self, connections, sleep):
        connect = connections["default"].ensure_connection
        connect.side_effect = [OperationalError, OperationalError, None]

        call_command("wait_for_db", stdout=StringIO())

        self.assertEqual(connect.call_count, 3)
        self.assertEqual(sleep.call_count, 2)
