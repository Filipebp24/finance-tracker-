import transaction 
import repository
import pandas as pd
from datetime import datetime

class BankStatementImporter:
    def __init__(self, filepath, repository):
        self.filepath = filepath 
        self.repository = repository

    def _parse_date(self, raw_date):
        date_obj = datetime.strptime(raw_date, "%m/%d/%y")
        final_date = date_obj.strftime("%Y-%m-%d")

        return final_date 

    def _map_type(self, detail):
        if detail == "DEBIT":
            detail = "Expense"
        elif detail == "CREDIT":
            detail = "Income"
        else:
            raise ValueError("Wrong input for detail")
        
        return detail

    def _is_duplicate(self, date, amount, description ):
        for transaction in self.repository.get_all():
            if transaction.date == date and transaction.amount == amount and transaction.description == description: 
                return True
            
        return False 
    
    def run(self):
        df = pd.read_csv(self.filepath)
        imported = 0 
        skipped = 0
        for index, row in df.iterrows():
            try:
                clean_date = self._parse_date(row["Posting Date"])
                clean_type = self._map_type(row["Details"])
            except (ValueError, KeyError):
                skipped += 1
                continue

            if self._is_duplicate(clean_date, row["Amount"], row["Description"]):
                skipped += 1
            else:
                self.repository.add(transaction.Transaction(clean_date, row["Description"], row["Amount"], clean_type, None, row["Balance"] ))
                imported += 1
        return f"Imported: {imported}, Skipped: {skipped}"
      
    
    
            

            
              
        
    