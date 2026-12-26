import math


# ------------------------------------------------------------------------------
# Challenge 1: Travel Currency Converter

euros = float(input("Enter amount in EUR: "))
rate = float(input("Enter exchange rate (EUR to USD): "))

gross_usd = euros * rate
fee = gross_usd * 0.02
net_usd = gross_usd - fee


print(f"Gross USD: ${gross_usd:.2f}")
print(f"Fee: ${fee:.2f}")
print(f"Net USD: ${net_usd:.2f}")

# ------------------------------------------------------------------------------
# Challenge 2: Pizza Party Slices & Leftovers


students = int(input("Enter number of students: "))
pizzas = int(input("Enter number of pizzas: "))
slices_per_pizza = int(input("Enter slices per pizza: "))


total_slices = pizzas * slices_per_pizza
slices_per_student = total_slices // students  # Tam sayı bölmesi (Integer division)
leftover_slices = total_slices % students      # Kalan bulma (Modulo)


print(f"Total slices: {total_slices}")
print(f"Slices per student: {slices_per_student}")
print(f"Leftover slices: {leftover_slices}")

import math

# ------------------------------------------------------------------------------
# Challenge 3: Sphere Geometry (Volume & Surface Area)


radius = float(input("Enter sphere radius: "))


volume = (4 / 3) * math.pi * (radius ** 3)
surface_area = 4 * math.pi * (radius ** 2)


print(f"Sphere Volume: {volume:.2f}")
print(f"Sphere Surface Area: {surface_area:.2f}")