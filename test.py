import transaction
import repository
import importer

print("=== Test 1: Transaction creation ===")
t = transaction.Transaction("2026-05-08", "DOMINOS", "27.10", "Expense", "Food", "1500.00")
print(t.to_dict())

print("\n=== Test 2: Transaction validation ===")
try:
    bad = transaction.Transaction("", "DOMINOS", "27.10", "Expense")
except ValueError as e:
    print("Caught error:", e)

print("\n=== Test 3: Repository add and load ===")
repo = repository.Repository("Financial_Info.csv")
repo.add(t)
print(f"Repository has {len(repo.get_all())} transaction(s)")

print("\n=== Test 4: Importer run ===")
imp = importer.importer("./bankStatemente.CSV", repo)
skipped = imp.run()
print(f"Total transactions in Financial_Info.csv: {len(repo.get_all())}")
print(f"Skipped rows: {len(skipped)}")
if skipped:
    print("Skipped row details:")
    for row in skipped:
        print(" -", dict(row))

print("\n=== Test 5: Duplicate detection ===")
imp2 = importer.importer("./bankStatemente.CSV", repo)
skipped2 = imp2.run()
print(f"After re-importing, total transactions: {len(repo.get_all())} (should be same as before)")
