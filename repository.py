import transaction 
import pandas as pd 

class Repository:
    def __init__(self, filepath):
        
        self.filepath = filepath 
        self.transaction = []
        self.load()

    def load(self):
        try:
            df = pd.read_csv(self.filepath)

            for index, row in df.iterrows():
                self.transaction.append(transaction.Transaction.from_dict(row))
        
        except FileNotFoundError:
            self.transaction = []
        except pd.errors.EmptyDataError:
            self.transaction = []
    
    def save(self):
        rows = []
        for i in self.transaction:
            rows.append(i.to_dict())
        df = pd.DataFrame(rows)
        df.to_csv(self.filepath, index=False)

    def add(self, transaction):
        self.transaction.append(transaction)
        self.save()

    def get_all(self):
        return self.transaction
    