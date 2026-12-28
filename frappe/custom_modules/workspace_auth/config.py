# Single source of truth for per-workspace login/signup portals.

WORKSPACE_PORTALS = [
	{
		"slug": "system",
		"aliases": ("system-framework", "admin", "dev"),
		"title": "System Framework",
		"subtitle": "Developers & Administrators Portal",
		"user_doctype": "SF User",
		"accent": "#94a3b8",
		"default_redirect": "/desk/system-framework",
		"ready": True,
	},
	{
		"slug": "drive",
		"aliases": ("drive-roles",),
		"title": "Drive Roles",
		"subtitle": "Drive Workspace Portal",
		"user_doctype": "DR User",
		"accent": "#06b6d4",
		"default_redirect": "/drive",
		"ready": False,
	},
	{
		"slug": "books",
		"aliases": ("books-roles",),
		"title": "Books Roles",
		"subtitle": "Books Portal",
		"user_doctype": "BR User",
		"accent": "#22c55e",
		"default_redirect": "/books",
		"ready": True,
	},
	{
		"slug": "accounting",
		"aliases": ("accounting-roles", "firm"),
		"title": "Accounting Roles",
		"subtitle": "Firm & Accounting Portal",
		"user_doctype": "AR User",
		"accent": "#3b82f6",
		"default_redirect": "/desk/erpnext-home",
		"ready": True,
	},
	{
		"slug": "hr",
		"aliases": ("human-resources", "hrms"),
		"title": "Human Resources",
		"subtitle": "HR & HRMS Portal",
		"user_doctype": "HR User",
		"accent": "#f97316",
		"default_redirect": "/desk/human-resources",
		"ready": False,
	},
	{
		"slug": "sales",
		"aliases": ("sales-support-portal", "support"),
		"title": "Sales Support Portal",
		"subtitle": "Sales, Support & Client Portal",
		"user_doctype": "SS User",
		"accent": "#a855f7",
		"default_redirect": "/desk/sales-support-portal",
		"ready": False,
	},
	{
		"slug": "buying",
		"aliases": ("buying-stock-logistics", "stock"),
		"title": "Buying Stock Logistics",
		"subtitle": "Buying, Stock & Logistics Portal",
		"user_doctype": "BS User",
		"accent": "#eab308",
		"default_redirect": "/desk/buying-stock-logistics",
		"ready": False,
	},
	{
		"slug": "manufacturing",
		"aliases": ("manufacturing-projects-quality", "projects"),
		"title": "Manufacturing Projects Quality",
		"subtitle": "Manufacturing, Projects & Quality Portal",
		"user_doctype": "MP User",
		"accent": "#ef4444",
		"default_redirect": "/desk/manufacturing-projects-quality",
		"ready": False,
	},
]


def get_portal_config(slug: str) -> dict | None:
	key = (slug or "").strip().lower()
	for portal in WORKSPACE_PORTALS:
		if key == portal["slug"] or key in portal["aliases"]:
			return portal
	return None
