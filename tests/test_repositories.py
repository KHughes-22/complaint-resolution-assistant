from src.data import connection_manager as lookups

def test_get_customer_returns_matching_customer():
    result = lookups.test_get_customer("CUS001")

    assert len(result) == 1
    assert result[0]["customer_id"] == "CUS001"
    assert result[0]["first_name"] == "William"
    assert result[0]["last_name"] == "Johnson"


def test_get_account_returns_matching_account():
    result = lookups.test_get_account("ACC001")

    assert len(result) == 1
    assert result[0]["account_id"] == "ACC001"
    assert result[0]["customer_id"] == "CUS001"
    assert result[0]["account_type"] == "Chequing"


def test_get_complaint_returns_matching_complaint():
    result = lookups.test_get_complaint("CMP016")

    assert len(result) == 1
    assert result[0]["complaint_id"] == "CMP016"
    assert result[0]["customer_id"] == "CUS003"
    assert result[0]["status"] == "UNDER_REVIEW"


def test_get_customer_returns_empty_list_when_missing():
    assert lookups.test_get_customer("CUS000") == []


def test_get_account_returns_empty_list_when_missing():
    assert lookups.test_get_account("ACC000") == []


def test_get_account_returns_empty_list_for_none():
    assert lookups.test_get_account(None) == []

def test_create_customer_complaint_returns_none():
    new_complaint = lookups.NewComplaint(
    complaint_id        ="CMP031",
    customer_id         ="CUS001",
    account_id          =None,
    channel             ="Phone",
    category            ="Fee Dispute",
    customer_narrative  ="Delay in account update",
    priority            ="Low",
    status              ="OPEN",
    assigned_employee_id="EMP010")
    lookups.test_create_customer_complaint(new_complaint)

    result = lookups.test_get_complaint("CMP031")
    assert len(result) == 1
    assert result[0]["complaint_id"] == "CMP031"
    assert result[0]["status"] == "OPEN"


def test_delete_customer_complaint_returns_none():
    #complaint created in the previous insert
    lookups.test_delete_customer_complaint("CMP031")

    assert lookups.test_get_complaint("CMP031") == []
