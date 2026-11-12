import csv
#from app.database.complaint import get_complaint

data = [

]

neccesarry_categories = {'complaint_id', 'customer_id', 'category', 'status', 'created_date', 'resolved_date'}

try:
    with open("course-materials/data/fixtures/complaints.csv", "r", newline='', encoding='utf-8') as file:
        columns = file.readline().rstrip("\r\n").split(",")
        for element in columns:
            if element not in neccesarry_categories:
                all_categories_correct = False
                data.append(f"{element} is not found in the neccesarry category list. ")
                print(f"{element} is not found in the neccesarry category list. ")
                
            else:
                neccesarry_categories.remove(element)
        if not neccesarry_categories:
            data.append('all neccessary categories are accounted for.')
        else:
            data.append(f'not all categories account for {neccesarry_categories}')
        status_count_dict = {}
        category_count_dict = {}
        for line in file:
            line = line.split(',')
            
            status_count_dict[(line[4])] = status_count_dict.get((line[4]), 0) + 1
            category_count_dict[line[3]] = category_count_dict.get(line[3], 0) + 1

        data.append(f'status counts {status_count_dict}')
        data.append(f'category counts {category_count_dict}')

        highest_status = ['', float('-inf')]
        total_volume = 120

        for key, value in status_count_dict.items():
            if value > highest_status[1]:
                highest_status[0] = key
                highest_status[1] = value
        status_percentage = highest_status[1] / total_volume * 100
        data.append(f"{highest_status[0]} has the highest amount of values at {status_percentage}")
        print(f"{highest_status[0]} has the highest amount of values at {status_percentage}")

        highest_category = ['', float('-inf')]
        for key, value in category_count_dict.items():
            if value > highest_category[1]:
                highest_category[0] = key
                highest_category[1] = value
        category_percentage = highest_category[1] / total_volume * 100
        data.append(f"{highest_category[0]} has the highest amount of categories at {category_percentage}")
        print(f"{highest_category[0]} has the highest amount of categories at {category_percentage}")

        
except FileNotFoundError:
    print('unable to open file')

print(data)

with open('output.csv', mode='w', newline='', encoding='utf-8') as file:
    writer = csv.writer(file)
    writer.writerow(["result"])

    for line in data:
        writer.writerow([line])
