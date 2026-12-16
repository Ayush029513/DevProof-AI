def check_value(x):

    if x == x:
        print("Always true")

    if x and x:
        print("Duplicate condition")

    if x is 10:
        print("Identity comparison")

    try:
        return x
    finally:
        return 0