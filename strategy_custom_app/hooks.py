app_name = "strategy_custom_app"
app_title = "Strategy Custom App"
app_publisher = "Oumar"
app_description = "Custom App"
app_email = "test@example.com"
app_license = "mit"
# required_apps = []

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
app_include_css = "/assets/strategy_custom_app/css/strategy_custom_app.css"
app_include_js = "/assets/strategy_custom_app/js/strategy_custom_app.js"

# include js, css files in header of web template
web_include_css = "/assets/strategy_custom_app/css/strategy_custom_web_app.css"
web_include_js = "/assets/strategy_custom_app/js/strategy_custom_web_app.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "strategy_custom_app/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "strategy_custom_app/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "strategy_custom_app.utils.jinja_methods",
# 	"filters": "strategy_custom_app.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "strategy_custom_app.install.before_install"
# after_install = "strategy_custom_app.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "strategy_custom_app.uninstall.before_uninstall"
# after_uninstall = "strategy_custom_app.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "strategy_custom_app.utils.before_app_install"
# after_app_install = "strategy_custom_app.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "strategy_custom_app.utils.before_app_uninstall"
# after_app_uninstall = "strategy_custom_app.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "strategy_custom_app.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

permission_query_conditions = {
	"Cadastral Parcel": "strategy_custom_app.strategy_custom_app.doctype.cadastral_parcel.cadastral_parcel.get_permission_query_conditions",
	"Enterprise": "strategy_custom_app.strategy_custom_app.doctype.enterprise.enterprise.get_permission_query_conditions", 
    "Enterprise Identification": "strategy_custom_app.strategy_custom_app.doctype.enterprise_identification.enterprise_identification.get_permission_query_conditions", 
}
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"strategy_custom_app.tasks.all"
# 	],
# 	"daily": [
# 		"strategy_custom_app.tasks.daily"
# 	],
# 	"hourly": [
# 		"strategy_custom_app.tasks.hourly"
# 	],
# 	"weekly": [
# 		"strategy_custom_app.tasks.weekly"
# 	],
# 	"monthly": [
# 		"strategy_custom_app.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "strategy_custom_app.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.core.doctype.user.user.sign_up": "strategy_custom_app.strategy_custom_app.api.sign_up"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "strategy_custom_app.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["strategy_custom_app.utils.before_request"]
# after_request = ["strategy_custom_app.utils.after_request"]

# Job Events
# ----------
# before_job = ["strategy_custom_app.utils.before_job"]
# after_job = ["strategy_custom_app.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"strategy_custom_app.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

fixtures = [
    "DocType Action",
    "DocType State",
    "Role",
    "Workflow",
    "Workflow State",
    "Workflow Action Master",
    "Custom DocPerm",
    # "Custom HTML Block",
]