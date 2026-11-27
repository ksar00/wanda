"""Role lists used for access control (RBAC).

The role names must match the role names in the database table roller.
"""

# Roles that see the website and the data API
DATA_ROLES = ["ejer", "sygeplejerske", "projektgruppe"]

# Roles that see the database overview
ADMIN_ROLES = ["projektgruppe"]