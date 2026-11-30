print("Multiplication Table")
for i in range(1,4):
    for j in range(1, 11):
        print(f"{i} x {j} = {i*j}")
    print("--------------------")

print("-----------------------------")

print("Number Guessing Game - Guess the target number below 10")
attempt = 0
target = 4
while True:
    num = int(input("Enter your guess: "))
    attempt += 1
    if num == target:
        print(f"Correct guess. You took {attempt} attempts.")
        break

print("-----------------------------")

print("Palindrome Checker")
def is_palindrome(s):
    s = s.lower()
    return s == s[::-1]

s = input("Enter a string to check if it's a palindrome: ")
if is_palindrome(s):
    print(f"{s} is a palindrome.")
else:
    print(f"{s} is not a palindrome.")

print("-----------------------------")

print("Word counter")
def count_words(s):
    words = s.split()
    return len(words)

s = input("Enter a string to count words: ")
print(f"Number of words in the string: {count_words(s)}")

print("-----------------------------")

print("Function to convert to title case")
def convert_to_title_case(s):
    result = ""
    words = s.split()
    for word in words:
        result += word.capitalize() + " "
    return result.strip()

s = input("Enter a string to convert to title case: ")
print(f"Title case: {convert_to_title_case(s)}")

print("-----------------------------")

print("Formatting a price table")

products = [
    {"name" : "Laptop", "price" : 75000.99},
    {"name" : "Smartphone", "price" : 15000.4991},
    {"name" : "Headphones", "price" : 2999.99},
    {"name" : "Keyboard", "price" : 1999.00},
]

print(f"{'Product':<20} {'Price':>20}")
print("-"*40)

for product in products:
    print(f"{product['name']:<20} {product['price']:>20.2f}")

