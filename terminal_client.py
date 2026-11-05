import httpx
from app.database.client import get_status_count
from app.database.customer import get_customer
from app.database.account import get_account
from app.database.complaint import *
from app.schema.complaint import NewComplaint

def get_user_input():
    return input(
        "Choose From the following: \n"
        "1. get customer information.\n"
        "2. Status count. \n"
        "3. Get account infomration.\n"
        "4. Get complaint infomration.\n"
        "5. Test insert into complaint. \n"
        "6. Read all customer complaints. \n"
    )



def read_customer(customer_id=None) -> None:
    """ Gives the customer information. Currently also prints all customer complaints.

    args:
        customer_id: A string containing the customer_id. Default None
    
    returns:
        None
    """
    if not customer_id:
        customer_id = input("please enter customer Id: ")
        print(exception_handling(f"http://127.0.0.1:8001/customer/{customer_id}", 'Customer'))



def read_account(account_id=None) -> None:
    """ prints the account information.

    args:
        account_id: A string containing the account_id. Default None
    
    returns:
        None
    """
    if not account_id:
        customer_account_id = input("please enter account id: ")

    print(exception_handling(f"http://127.0.0.1:8001/account/{account_id}", 'Account'))



def read_complaint(compalint_id=None) -> None:
    """ prints the specified complaint

    args:
        complaint_id: A string containing the complaint id. Default None
    
    returns:
        None
    """
    if not complaint_id:
        complaint_id = input()
    exception_handling(f"http://127.0.0.1:8001/complaint/{complaint_id}", 'Complaint')



def view_status_count() -> None:
    """ prints the result for amount of status's in our database

    args:
        None
    
    returns:
        None
    """
    result = get_status_count()

    for element in result.data:
        print(element)
    print(result.count)

def read_all_customer_complaints() -> None:
    """ prints all customer complaints.

    args:
        customer_id: the customer id in which to print all complaints from
    
    returns:
        None
    """
    customer_id = input('please eneter you customer_id: ')
    if customer_id:
        result = exception_handling(
            f"http://127.0.0.1:8001/complaint/customer/{customer_id}", 'Complaint'
            )
        for complaint in result:
            print(complaint, end='\n\n')
    else:
        print("No customer_id Input")


#Testing to insert for customer CUS001/ account ACC001
def create_complaint():
    new_complaint = NewComplaint(
    complaint_id        ="CMP031",
    customer_id         ="CUS001",
    account_id          =None,
    channel             ="Phone",
    category            ="Fee Dispute",
    customer_narrative  ="Delay in account update",
    priority            ="Low",
    status              ="OPEN",
    assigned_employee_id="EMP010")
    create_customer_complaint(new_complaint)

def exception_handling(url: str, resource: str):
    response =''
    try:
        response = httpx.get(url, timeout=10.0)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as error:
        print(f"Unable to retrieve {resource}")
        print(error.response.status_code)
        print(error.response.text)
    except httpx.RequestError:
        print("Unable to connect to the API.")
    if not response:
        raise httpx.HTTPException(
            status_code=404,
            detail=f"{resource} not found"
        )
    return None

if __name__ == '__main__':
    user_input = get_user_input()

    match user_input:
        case "1":
            read_customer()
        case "2":
            view_status_count()
        case "3":
            read_account()
        case "4":
            read_complaint()
        case "5":
            create_complaint()
        case "6":
            read_all_customer_complaints()
        case _:
            "Invalid Input"
