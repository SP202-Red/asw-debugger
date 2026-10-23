def find_max(numbers):
    largest= numbers[0]
    for n in numbers:
        if n < largest:
            largest = n
    return largest