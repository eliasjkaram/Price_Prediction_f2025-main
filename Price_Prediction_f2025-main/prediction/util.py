

def db_reader(DB):
    cols = list(DB.columns)
    fieldDB = []
    for col in cols:
        fieldDB.append(list(DB[col][:2000]))
    
    return [cols, fieldDB]

def lastestdate_getter(client, prefix):
    contents = client.list_objects_v2(Bucket = "stockproj2", Prefix = prefix)['Contents']
    keys = [content['Key'] for content in contents]
    print("ttt: ", keys)
    folder_names = set()
    for key in keys:
        if key.split("/")[0] == prefix:
            folder_names.add(key.split("/")[1])
    print(folder_names)
    try:
        folder_names.remove('')
    except:
        pass

    if len(folder_names) == 0:
        return ['']
    else:
        return folder_names
    
def upload_check(uploaded_files):
    num_option = 0
    num_stock = 0

    for file_name in uploaded_files:
        if 'options' in str(file_name): num_option += 1
        elif 'stocks' in str(file_name): num_stock += 1
    
    if num_stock == num_option: 
        return True
    else:
        return False
    
def filekey_getter(client, folder_options, limit = 1):

    keys = {}
    try:
        for folder_option in folder_options:
            response = client.list_objects_v2(Bucket = "stockproj", Prefix = f'stockdb/{folder_option}')
            contents = response['Contents']

            while len(response['Contents']) == 1000:
                token = response['NextContinuationToken']
                response = client.list_objects_v2(Bucket = "stockproj", Prefix = f'stockdb/{folder_option}', ContinuationToken=token)
                contents.extend(response['Contents'])
                

            keys_all = [content['Key'] for content in contents if '.csv' in content['Key']]
            if len(keys_all) < limit:
                raise ValueError(f"Number of Historical data({len(keys_all)}) is smaller than requested limit({limit})")
            keys.update({folder_option: keys_all[-limit:]})
        return keys
    
    except ValueError as e:
        print(f"Error: {e}")

def encrypt(api_key):
    return ''.join(chr(ord(char) + 1) for char in api_key)

def decrypt(api_key):
    return ''.join(chr(ord(char) - 1) for char in api_key)