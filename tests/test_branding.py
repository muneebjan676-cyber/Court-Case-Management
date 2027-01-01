"""Import-level checks for the application's visual identity."""
import unittest

from app.branding import APP_NAME, CREATOR_NAME, BrandWatermarkWidget, SplashDialog, make_app_icon
from app.about_dialog import AboutDialog


class TestBrandingModules(unittest.TestCase):
    def test_creator_identity_is_centralized(self):
        self.assertEqual(CREATOR_NAME, "فريد احمد منيب")
        self.assertTrue(APP_NAME)

    def test_branding_widgets_and_icon_factory_are_available(self):
        self.assertTrue(callable(BrandWatermarkWidget))
        self.assertTrue(callable(SplashDialog))
        self.assertTrue(callable(AboutDialog))
        self.assertTrue(callable(make_app_icon))


if __name__ == "__main__":
    unittest.main()
