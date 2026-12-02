from pydantic import BaseModel


class IncomeData(BaseModel):
    applicant_name: str = ""
    father_name: str = ""
    mother_name: str = ""
    dob: str = ""            # DD/MM/YYYY
    gender: str = ""         # Male / Female / Other
    aadhaar_number: str = ""
    mobile: str = ""
    email: str = ""
    address: str = ""
    village_city: str = ""
    tehsil: str = ""
    district: str = ""
    state: str = ""
    pincode: str = ""
    occupation: str = ""
    annual_income: str = ""  # sirf number
    income_source: str = ""
    purpose: str = ""
