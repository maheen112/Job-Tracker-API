import os

import requests
import streamlit as st


API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
REQUEST_TIMEOUT = 10
APPLICATION_STATUSES = [
    "saved",
    "applied",
    "interview",
    "offer",
    "rejected",
]
PAGE_SIZE = 20

st.set_page_config(
    page_title="Job Tracker",
    page_icon="💼",
    layout="wide",
)

if "token" not in st.session_state:
    st.session_state.token = None
if "application_offset" not in st.session_state:
    st.session_state.application_offset = 0


def api_error_message(response: requests.Response) -> str:
    try:
        detail = response.json().get("detail")
    except (ValueError, AttributeError):
        return f"The API returned an error (HTTP {response.status_code})."

    if isinstance(detail, str):
        return detail

    if isinstance(detail, list):
        messages = []
        for item in detail:
            if isinstance(item, dict):
                location = item.get("loc", [])
                field = ".".join(str(part) for part in location if part != "body")
                message = item.get("msg", "Invalid value")
                messages.append(f"{field}: {message}" if field else message)
        if messages:
            return "Please check your input:\n\n" + "\n".join(
                f"- {message}" for message in messages
            )

    return f"The API returned an error (HTTP {response.status_code})."


def api_request(method: str, path: str, token: str | None = None, **kwargs):
    headers = kwargs.pop("headers", {})
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = requests.request(
            method,
            f"{API_URL}{path}",
            headers=headers,
            timeout=REQUEST_TIMEOUT,
            **kwargs,
        )
    except requests.exceptions.ConnectionError:
        st.error(
            f"Cannot reach the API at {API_URL}. "
            "Make sure the FastAPI server is running."
        )
        return None
    except requests.exceptions.Timeout:
        st.error("The API request timed out. Please try again.")
        return None
    except requests.exceptions.RequestException:
        st.error("The request to the API failed. Please try again.")
        return None

    if token and response.status_code == 401:
        st.session_state.token = None
        st.session_state.flash = "Your session expired. Please log in again."
        st.rerun()

    if not response.ok:
        st.error(api_error_message(response))
        return None

    return response


def response_json(response: requests.Response):
    try:
        return response.json()
    except ValueError:
        st.error("The API returned an invalid response.")
        return None


def api_get(path: str, token: str, **kwargs):
    response = api_request("GET", path, token, **kwargs)
    if response is None:
        return None
    return response_json(response)


def rerun_with_message(message: str) -> None:
    st.session_state.flash = message
    st.rerun()


def show_authentication() -> None:
    st.title("💼 Job Tracker")
    st.caption("Keep your job search organized, from saved roles to offers.")

    login_tab, register_tab = st.tabs(["Log in", "Create account"])

    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email", autocomplete="email")
            password = st.text_input(
                "Password",
                type="password",
                autocomplete="current-password",
            )
            submitted = st.form_submit_button("Log in", type="primary")

        if submitted:
            response = api_request(
                "POST",
                "/login",
                data={"username": email, "password": password},
            )
            if response is not None:
                token_data = response_json(response)
                if isinstance(token_data, dict) and token_data.get("access_token"):
                    st.session_state.token = token_data["access_token"]
                    st.rerun()
                else:
                    st.error("The API did not return an access token.")

    with register_tab:
        with st.form("register_form"):
            new_email = st.text_input("Email", key="register_email")
            new_password = st.text_input(
                "Password (8–12 characters)",
                type="password",
                key="register_password",
            )
            registered = st.form_submit_button(
                "Create account",
                type="primary",
            )

        if registered:
            response = api_request(
                "POST",
                "/users",
                json={"email": new_email, "password": new_password},
            )
            if response is not None:
                st.success("Account created. You can now log in.")


def load_companies(token: str) -> list[dict] | None:
    companies = api_get("/companies", token)
    if companies is None:
        return None
    if not isinstance(companies, list):
        st.error("The API returned an unexpected companies response.")
        return None
    return companies


def show_dashboard(token: str) -> None:
    st.header("Your job search")

    summary = api_get("/analytics/summary", token)
    if not isinstance(summary, dict):
        if summary is not None:
            st.error("The API returned an unexpected analytics response.")
        return

    counts = summary.get("by_status", {})
    if not isinstance(counts, dict):
        st.error("The API returned invalid status counts.")
        return

    metric_columns = st.columns(len(APPLICATION_STATUSES) + 1)
    metric_columns[0].metric("Total applications", summary.get("total", 0))
    for column, status in zip(metric_columns[1:], APPLICATION_STATUSES):
        column.metric(status.title(), counts.get(status, 0))

    left_column, right_column = st.columns([1, 1])
    with left_column:
        st.subheader("Applications by status")
        if counts:
            chart_data = {
                "Status": list(counts.keys()),
                "Applications": list(counts.values()),
            }
            st.bar_chart(chart_data, x="Status", y="Applications")
        else:
            st.info("Your status breakdown will appear after you add applications.")

    with right_column:
        st.subheader("Recently added")
        applications = api_get(
            "/applications",
            token,
            params={"limit": 5, "offset": 0},
        )
        if not isinstance(applications, list):
            if applications is not None:
                st.error("The API returned an unexpected applications response.")
            return

        companies = load_companies(token)
        if companies is None:
            return
        company_names = {
            company["id"]: company["name"]
            for company in companies
            if isinstance(company, dict) and "id" in company and "name" in company
        }
        recent_rows = [
            {
                "Role": application.get("role_title", ""),
                "Company": company_names.get(
                    application.get("company_id"), "Unknown company"
                ),
                "Status": str(application.get("status", "")).title(),
            }
            for application in applications
            if isinstance(application, dict)
        ]
        if recent_rows:
            st.dataframe(recent_rows, hide_index=True, width="stretch")
        else:
            st.info("No applications yet. Add one from the Applications page.")


def reset_application_offset() -> None:
    st.session_state.application_offset = 0


def create_application_form(
    token: str,
    companies: list[dict],
    company_names: dict[int, str],
) -> None:
    with st.expander("Add an application", expanded=False):
        if not companies:
            st.info("Add a company before creating an application.")
            return

        with st.form("create_application_form"):
            company_id = st.selectbox(
                "Company",
                options=[company["id"] for company in companies],
                format_func=lambda value: company_names.get(value, str(value)),
            )
            role_title = st.text_input("Role title")
            status = st.selectbox("Status", APPLICATION_STATUSES)

            first_column, second_column = st.columns(2)
            with first_column:
                source = st.text_input("Source (optional)")
                salary_range = st.text_input("Salary range (optional)")
            with second_column:
                job_url = st.text_input("Job URL (optional)")
                notes = st.text_input("Notes (optional)")

            submitted = st.form_submit_button(
                "Save application",
                type="primary",
            )

        if submitted:
            if not role_title.strip():
                st.error("Enter a role title.")
                return

            payload = {
                "company_id": company_id,
                "role_title": role_title.strip(),
                "status": status,
                "source": source.strip() or None,
                "salary_range": salary_range.strip() or None,
                "job_url": job_url.strip() or None,
                "notes": notes.strip() or None,
            }
            response = api_request(
                "POST",
                "/applications",
                token,
                json=payload,
            )
            if response is not None:
                rerun_with_message("Application added.")


def show_application(application: dict, company_name: str, token: str) -> None:
    application_id = application.get("id")
    role_title = application.get("role_title", "Untitled role")
    status = application.get("status", "saved")

    with st.expander(f"{role_title} · {company_name} · {status.title()}"):
        details = [
            ("Source", application.get("source")),
            ("Salary", application.get("salary_range")),
            ("Job URL", application.get("job_url")),
            ("Deadline", application.get("deadline")),
            ("Notes", application.get("notes")),
        ]
        for label, value in details:
            if value:
                st.write(f"**{label}:** {value}")

        with st.form(f"edit_application_{application_id}"):
            updated_title = st.text_input(
                "Role title",
                value=role_title,
                key=f"title_{application_id}",
            )
            try:
                selected_status = APPLICATION_STATUSES.index(status)
            except ValueError:
                selected_status = 0
            updated_status = st.selectbox(
                "Status",
                APPLICATION_STATUSES,
                index=selected_status,
                key=f"status_{application_id}",
            )
            updated_notes = st.text_area(
                "Notes",
                value=application.get("notes") or "",
                key=f"notes_{application_id}",
            )
            saved = st.form_submit_button("Save changes")

        if saved:
            if not updated_title.strip():
                st.error("Role title cannot be empty.")
            else:
                response = api_request(
                    "PATCH",
                    f"/applications/{application_id}",
                    token,
                    json={
                        "role_title": updated_title.strip(),
                        "status": updated_status,
                        "notes": updated_notes.strip() or None,
                    },
                )
                if response is not None:
                    rerun_with_message("Application updated.")

        with st.form(f"delete_application_{application_id}"):
            confirmed = st.checkbox(
                "I understand this permanently deletes the application",
                key=f"confirm_delete_{application_id}",
            )
            deleted = st.form_submit_button("Delete application")

        if deleted:
            if not confirmed:
                st.warning("Confirm deletion before continuing.")
            else:
                response = api_request(
                    "DELETE",
                    f"/applications/{application_id}",
                    token,
                )
                if response is not None:
                    rerun_with_message("Application deleted.")


def show_applications(token: str) -> None:
    st.header("Applications")

    companies = load_companies(token)
    if companies is None:
        return
    company_names = {
        company["id"]: company["name"]
        for company in companies
        if isinstance(company, dict) and "id" in company and "name" in company
    }

    create_application_form(token, companies, company_names)

    filter_columns = st.columns(2)
    with filter_columns[0]:
        selected_status = st.selectbox(
            "Filter by status",
            options=["All statuses", *APPLICATION_STATUSES],
            key="filter_status",
            on_change=reset_application_offset,
        )
    with filter_columns[1]:
        selected_company = st.selectbox(
            "Filter by company",
            options=[None, *company_names.keys()],
            format_func=lambda value: (
                "All companies"
                if value is None
                else company_names.get(value, str(value))
            ),
            key="filter_company",
            on_change=reset_application_offset,
        )

    params = {"limit": PAGE_SIZE, "offset": st.session_state.application_offset}
    if selected_status != "All statuses":
        params["status"] = selected_status
    if selected_company is not None:
        params["company_id"] = selected_company

    applications = api_get("/applications", token, params=params)
    if not isinstance(applications, list):
        if applications is not None:
            st.error("The API returned an unexpected applications response.")
        return

    if not applications and st.session_state.application_offset > 0:
        st.session_state.application_offset = 0
        st.rerun()

    previous_column, page_column, next_column = st.columns([1, 3, 1])
    with previous_column:
        if st.button(
            "← Previous",
            disabled=st.session_state.application_offset == 0,
            key="previous_applications",
        ):
            st.session_state.application_offset = max(
                0,
                st.session_state.application_offset - PAGE_SIZE,
            )
            st.rerun()
    with page_column:
        page_number = st.session_state.application_offset // PAGE_SIZE + 1
        st.write(f"Page {page_number}")
    with next_column:
        if st.button(
            "Next →",
            disabled=len(applications) < PAGE_SIZE,
            key="next_applications",
        ):
            st.session_state.application_offset += PAGE_SIZE
            st.rerun()

    if not applications:
        st.info("No applications match these filters.")
        return

    for application in applications:
        if not isinstance(application, dict):
            continue
        company_name = company_names.get(
            application.get("company_id"),
            "Unknown company",
        )
        show_application(application, company_name, token)


def show_companies(token: str) -> None:
    st.header("Companies")

    with st.expander("Add a company", expanded=False):
        with st.form("create_company_form"):
            name = st.text_input("Company name")
            website = st.text_input("Website (optional)")
            notes = st.text_area("Notes (optional)")
            submitted = st.form_submit_button(
                "Save company",
                type="primary",
            )

        if submitted:
            if not name.strip():
                st.error("Enter a company name.")
            else:
                response = api_request(
                    "POST",
                    "/companies",
                    token,
                    json={
                        "name": name.strip(),
                        "website": website.strip() or None,
                        "notes": notes.strip() or None,
                    },
                )
                if response is not None:
                    rerun_with_message("Company added.")

    companies = load_companies(token)
    if companies is None:
        return
    if not companies:
        st.info("No companies yet. Add one to start tracking applications.")
        return

    for company in companies:
        if not isinstance(company, dict):
            continue
        with st.container(border=True):
            st.subheader(company.get("name", "Unnamed company"))
            if company.get("website"):
                st.write(company["website"])
            if company.get("notes"):
                st.write(company["notes"])


def show_authenticated_app() -> None:
    token = st.session_state.token
    current_user = api_get("/me", token)
    if not isinstance(current_user, dict):
        if current_user is not None:
            st.error("The API returned an unexpected user response.")
        st.stop()

    flash = st.session_state.pop("flash", None)
    if flash:
        st.success(flash)

    with st.sidebar:
        st.title("💼 Job Tracker")
        st.caption(current_user.get("email", "Signed in"))
        page = st.radio(
            "Navigation",
            ["Dashboard", "Applications", "Companies"],
            label_visibility="collapsed",
        )
        if st.button("Log out", use_container_width=True):
            st.session_state.token = None
            st.rerun()

    if page == "Dashboard":
        show_dashboard(token)
    elif page == "Applications":
        show_applications(token)
    else:
        show_companies(token)


if st.session_state.token is None:
    show_authentication()
else:
    show_authenticated_app()