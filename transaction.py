class Transaction:
    def __init__(self, date, description, amount, type1, category=None, balance=None):
    
        try:
             self.amount = float(amount)
        except ValueError:
             raise ValueError("Amount must be a number")

        self.date = date
        self.description = description
        self.type1 = type1
        self.category = category 
        self.balance = balance 
        self._validate()
        

    def _validate(self):
        if not self.date or not self.description or not self.amount or not self.type1: 
            raise ValueError("All fields are required")

        if self.type1 not in ("Income", "Expense"):
            raise ValueError("Type must be Income or Expense")
        
    def to_dict(self):
        column_dic = {"Date":self.date, "Description":self.description, "Amount":self.amount,"Type":self.type1, "Category":self.category, "Balance": self.balance}

        return column_dic
    
    @classmethod
    def from_dict(cls, row_dict):
        date = row_dict["Date"]
        description = row_dict["Description"]
        amount = row_dict["Amount"]
        type1 = row_dict["Type"]
        category = row_dict["Category"]
        balance = float(row_dict["Balance"]) if row_dict["Balance"] else None

        return cls(date, description, amount, type1, category, balance)