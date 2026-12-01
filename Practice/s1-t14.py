print("Calculator functions")
def add(x,y):
    ''' Add two numbers'''
    return x + y

def subtract(x,y):
    ''' Subtract two numbers'''
    return x - y

def multiply(x,y):
    ''' Multiply two numbers'''
    return x * y

def divide(x,y):
    ''' Divide two numbers'''
    try:
        return x / y
    except ZeroDivisionError:
        return "Error: Division by zero is not allowed."

print("Sum (10, 5):", add(10, 5))
print("Difference (10, 5):", subtract(10, 5))
print("Product (10, 5):", multiply(10, 5))
print("Quotient (10, 5):", divide(10, 5))
print("Quotient (10, 0):", divide(10, 0))
print("\n")

print("Scope")
#Demonstrate local and global scope with global and nonlocal keywords
x = 10 

print(f"Value of x outside all functions initially: {x}") 
def func():
    y = 20
    print(f"Inside func: x = {x}, y = {y}")
func()
# print(y)  #not accessible as y has local scope inside func()

def func1():
    x = 30
    print(f"Value of x inside func1 before modification: {x}")
    x += 5
    print(f"Value of x inside func1 after modification: {x}")
func1()
print(f"Value of x outside func1 after it executes: {x}")

def func2():
    global x  #modifies global x
    x += 1
    print(f"Value of x inside func2: {x}")

func2()
print(f"Value of x outside func2 after func2 is called: {x}")

#nonlocal keyword: Used in nested functions to modify a 
#variable belonging to the nearest enclosing function, but not the global scope.
x = 1
def outer():
    x = 10

    def inner():
        nonlocal x
        x = 20

    inner()
    print(f"Value of x in outer(): {x}")

outer()
print(x)  # x remains as 1 as nonlocal does not modify global values

print("\n")

print("Comprehensions")
l = [x for x in range(11)]
print(l)

l = [x for x in range(11) if x%2 == 0]
print(l)

products = ["apple", "banana", "milk", "bread"]
prooducts_upper = [product.upper() for product in products]
print(prooducts_upper)

l = ['a', 'abc', 'def', 'b', 'ac', 'abcde']
l2 = [x for x in l if len(x)>2]
print(l2)

d = {x:x**2 for x in range(1,6)}
print(d)

s = {x for x in [1, 2, 3, 3, 2, 4, 1]}
print(s)

#Flatten a nested list
matrix = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
flat = [num for row in matrix for num in row]
print(flat)

numbers = [1, 2, 3, 4, 5, 6, 7, 8]
result = ["Even" if x % 2 == 0 else "Odd" for x in numbers]
print(result)

letters = ['A', 'B', 'C']
numbers = [1, 2, 3]
pairs = [(letter, num) for letter in letters for num in numbers]
print(pairs)
