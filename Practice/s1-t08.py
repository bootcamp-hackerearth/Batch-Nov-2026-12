num = 1
s = "Python"
float_num = 10.2
flag = True
l=[1, 2, 3]
t = (1, 2, 3)
d = {"name": "John", "age": 30}
print(type(num))
print(type(s))
print(type(float_num))
print(type(flag))
print(type(l))
print(type(t))
print(type(d))

print("--------------------------------------------")

def calculator(x,y):
    try:
        print("The sum is: ", x+y)
        print("The difference is: ", x-y)
        print("The product is: ", x*y)
        print("The quotient is: ", x/y)
    except ZeroDivisionError as e:
        print("Error: Division by zero is not allowed.")

calculator(10, 5)
calculator(10, 0)

print("--------------------------------------------")

def compute_grade(score):
    if score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    else:
        return "F"

print(compute_grade(85))
print(compute_grade(72))