import sys
from hash import hash

if len(sys.argv) < 2:
    print("Give the password")
    password = ""
    while len(password) < 8:
        password = input("Enter in password of length 8: ")
        if password == "":
            sys.exit(1)
else: 
    password = sys.argv[1]

hashed, salt = hash(password)
with open("./password", "w") as file:
    file.write(hashed + " " + salt)
