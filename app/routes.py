"""Web routes for SupplyGuard AI."""

from flask import Blueprint, current_app, render_template


main_blueprint = Blueprint(
    "main",
    __name__,
)


@main_blueprint.get("/")
def dashboard():
    """
    Display the temporary SupplyGuard AI dashboard.

    The real dashboard metrics and database queries will be implemented
    during Hour 6.
    """
    return render_template(
        "dashboard.html",
        app_name=current_app.config["APP_NAME"],
        synthetic_data_notice=current_app.config[
            "SYNTHETIC_DATA_NOTICE"
        ],
    )