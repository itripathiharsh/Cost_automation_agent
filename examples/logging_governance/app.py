# Missing standard python logging module
def do_work():
    print("STARTING WORK") # violation: use logging.info instead of print
    # ... logic ...
    print("WORK COMPLETED") # violation
