l = [1, 2, 3]
print(l)
l.append(4)
print(l)
l.extend([5, 6])
print(l)
print(f"Length of the list: {len(l)}")
print(f"Popped element: {l.pop()}")
print(l)
print(l[0])
print(l[0:2])
l.remove(2)
print(l)
l.pop(0)
print(l)
print('\n\n')

#Shallow copy of a list is just a referece to the original list. Changes affect both lists.
old_list = [1, 2, 3]
new_list = old_list

new_list[0] = 100

print(old_list) 
print(new_list) 
print('-------------------------')

# deep copy creates a new list independent of the original one.
old_list = [1, 2, 3]
new_list = old_list.copy()

new_list[0] = 200

print(old_list)  
print(new_list)  
print('-------------------------')

old_list = [1, 2, 3]
new_list = old_list[:]

new_list[0] = 300

print(old_list)  
print(new_list)  
print('-------------------------')

old_list = [1, 2, 3]
new_list = list(old_list)

new_list[0] = 400

print(old_list)  
print(new_list)  
print('-------------------------')

print("Set operations")
l1 = [1, 2, 2, 3, 3, 4]
l2 = [3, 4, 5, 6, 6, 6]
a = set(l1)
b = set(l2)
print(f"First set: {a}")
print(f"Second set: {b}")
print(f"Union: {a | b}")
print(f"Intersection: {a & b}")
print(f"Difference (a - b): {a - b}")
print(f"Difference (b - a): {b - a}")
print(f"Symmetric difference: {a ^ b}")   # union - intersection


print('\n\n')

print("Inventory manager")
'''
Items stored as {name:price}
'''
items = {}
def add_item(name, price):
    items[name] = price
    print(f"Item {name} added successfully")

def search_item(name):

    return "Item not found" if name not in items else f"Item found: {name} - {items[name]}"

def delete_item(name):

    if name not in items:
        return "Item not found"
    else:
        del items[name]
        return "Deleted"

def update_item(name, new_value):
    if name not in items:
        print("Item not found")
    else:
        items[name] = new_value
        return "Updated"

add_item("Apple", 10)
add_item("Banana", 20)
print(search_item("Apple"))
print(search_item("Mango"))
print(items)
print(delete_item("Mango"))
print(delete_item("Banana"))
print(items)
print(update_item("Apple", 15))
print(items)
