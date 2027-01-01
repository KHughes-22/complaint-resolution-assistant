"""Exercise 3.2.2: one call per route, checking status code and response keys.""" 

from tests.api.conftest import ANALYST, SUPERVISOR 

def test_customer_returns_exactly_four_keys(client): 
    r = client.get("/customers/CUS002", headers=ANALYST) 
    assert r.status_code == 200, r.json()
    assert set(r.json()) == {"customer_id", "first_name", "last_name", "segment"} 

  
def test_patch_status(client): 
    r = client.patch("/complaints/CMP001/status", headers=ANALYST, 
                     json={"target_status": "In Review", "reason": "Picked up for review"}) 
    assert r.status_code == 200, r.json()
    assert r.json()["status"] == "In Review" and r.json()["changed_by"] == "EMP001" 
    assert r.json()["audit_event_id"] == "AUD-000006"   # names the new history row H00006 

  

  

# TODO: four more tests (Step 5) 

# def test_patch_status_reject(client): 
#     r = client.patch("/complaints/CMP001/status", headers=ANALYST, 
#                      json={"target_status": "Closed", "reason": "Needs to be closed"}) 
    #assert r.status_code == 140
    #assert r.json()["status"] == "In Review"
