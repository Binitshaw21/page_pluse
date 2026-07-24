import os
from typing import TYPE_CHECKING

# Help static type checkers while still handling runtime import failures.
if TYPE_CHECKING:
	# For type checkers only - this won't run at runtime and avoids unresolved import warnings.
	from django.core.wsgi import get_wsgi_application  # type: ignore
else:
	try:
		from django.core.wsgi import get_wsgi_application
	except Exception as exc:  # ImportError or module resolution issues
		raise RuntimeError(
			"Django import failed. Ensure Django is installed and the PYTHONPATH is correct. "
			"Original error: {}".format(exc)
		)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'page_pulse.settings')

application = get_wsgi_application()

# MANDATORY FOR VERCEL: Export 'app' so the serverless runtime can detect Django
app = application