def add(a: int, b: int) -> int:
    return a + b

def subtract(a: int, b: int) -> int:
    return a - b

def multiply(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return a * b

def divide(a: int, b: int) -> float:
    return a / b

def main():
    if add(3, 5) == 8:
        return True
    else:
        return False

if __name__ == "__main__":
    main()