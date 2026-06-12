import re
import os

def clean_rtf_csv(input_path, output_path):
    with open(input_path, 'r') as f:
        content = f.read()
    
    # Simple RTF text extraction for this specific format
    # Remove RTF header/footer and escape sequences
    # The content we want starts after the header and is plain text (mostly)
    
    # Look for the header line which we know starts with "food_name" or "biomarker"
    lines = content.split('\n')
    clean_lines = []
    
    capture = False
    for line in lines:
        if "biomarker,gender" in line or "food_name,food_group" in line:
            capture = True
            # Remove RTF formatting from the start of the line if any
            # The files show: \f0\fs24 \cf0 biomarker,...
            # We can use regex to find the start of the CSV content
            match = re.search(r'(biomarker,|food_name,).*', line)
            if match:
                clean_lines.append(match.group(0).replace('\\', ''))
            continue
            
        if capture:
            if '}' in line and len(line.strip()) == 1: # End of RTF block usually
                break
            # Remove basic RTF control words if present at start
            clean_line = line.strip()
            if clean_line.endswith('\\'):
                clean_line = clean_line[:-1]
            if clean_line:
                clean_lines.append(clean_line)

    with open(output_path, 'w') as f:
        f.write('\n'.join(clean_lines))
    print(f"Cleaned {input_path} -> {output_path}")

base_dir = "/Users/ankush/Documents/MINOR 1"
clean_rtf_csv(os.path.join(base_dir, "MEN.csv"), os.path.join(base_dir, "men_clean.csv"))
clean_rtf_csv(os.path.join(base_dir, "WOMEN.csv"), os.path.join(base_dir, "women_clean.csv"))
clean_rtf_csv(os.path.join(base_dir, "FOOD.csv"), os.path.join(base_dir, "food_clean.csv"))
