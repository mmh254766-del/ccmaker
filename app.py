from flask import Flask, request, jsonify
import random
import datetime
import string

app = Flask(__name__)

class MasterCardGenerator:
    def __init__(self, bin_prefix):
        # মাস্টারকার্ড BIN রেঞ্জ: 51-55, 2221-2720
        self.bin_prefix = str(bin_prefix)
        self.validate_bin()
    
    def validate_bin(self):
        """সহজ BIN ভ্যালিডেশন (শুধু ফরম্যাট চেক)"""
        if not self.bin_prefix.isdigit():
            raise ValueError("BIN must contain only digits")
        if len(self.bin_prefix) < 6 or len(self.bin_prefix) > 8:
            raise ValueError("BIN must be 6-8 digits long")
        
        # মাস্টারকার্ড ফরম্যাট চেক
        first_two = int(self.bin_prefix[:2])
        first_four = int(self.bin_prefix[:4])
        
        is_valid_mastercard = (
            (51 <= first_two <= 55) or 
            (2221 <= first_four <= 2720)
        )
        
        if not is_valid_mastercard:
            print(f"⚠️ Warning: BIN {self.bin_prefix} may not be valid MasterCard range")
    
    def generate_card(self):
        """একটি মাস্টারকার্ড জেনারেট করুন"""
        # কার্ড নম্বর জেনারেট (16 ডিজিট)
        needed_length = 16 - len(self.bin_prefix)
        random_digits = ''.join([str(random.randint(0, 9)) for _ in range(needed_length - 1)])
        
        # Luhn অ্যালগরিদমের জন্য শেষ ডিজিট ক্যালকুলেট
        card_without_check = self.bin_prefix + random_digits
        check_digit = self.calculate_luhn_check_digit(card_without_check)
        card_number = card_without_check + str(check_digit)
        
        # এক্সপাইরি ডেট (বর্তমান তারিখ থেকে 1-5 বছর)
        current_year = datetime.datetime.now().year
        exp_year = current_year + random.randint(1, 5)
        exp_month = random.randint(1, 12)
        
        # CVV (3 ডিজিট)
        cvv = ''.join([str(random.randint(0, 9)) for _ in range(3)])
        
        # কার্ডহোল্ডার নাম
        first_names = ["John", "Jane", "Robert", "Maria", "David", "Sarah", "Michael", "Lisa"]
        last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis"]
        
        name = f"{random.choice(first_names)} {random.choice(last_names)}"
        
        return {
            "card_number": self.format_card_number(card_number),
            "expiry": f"{exp_month:02d}/{exp_year}",
            "cvv": cvv,
            "cardholder_name": name,
            "bin": self.bin_prefix,
            "type": "MasterCard"
        }
    
    def calculate_luhn_check_digit(self, number):
        """Luhn অ্যালগরিদম ডিজিট ক্যালকুলেশন"""
        def digits_of(n):
            return [int(d) for d in str(n)]
        
        digits = digits_of(number)
        odd_digits = digits[-1::-2]
        even_digits = digits[-2::-2]
        
        checksum = sum(odd_digits)
        for d in even_digits:
            checksum += sum(digits_of(d * 2))
        
        return (10 - (checksum % 10)) % 10
    
    def format_card_number(self, number):
        """XXXX-XXXX-XXXX-XXXX ফরম্যাট"""
        return '-'.join([number[i:i+4] for i in range(0, len(number), 4)])
    
    def generate_batch(self, count=10):
        """একাধিক কার্ড জেনারেট করুন"""
        return [self.generate_card() for _ in range(count)]

@app.route('/')
def home():
    return jsonify({
        "message": "MasterCard Generator API",
        "endpoints": {
            "generate": "/generate?bin=543210&count=10",
            "health": "/health",
            "validate_bin": "/validate?bin=543210"
        },
        "usage": "Add ?bin=543210&count=10 to generate 10 cards with that BIN"
    })

@app.route('/health')
def health():
    return jsonify({"status": "active", "service": "mastercard-generator"})

@app.route('/validate')
def validate_bin():
    bin_param = request.args.get('bin', '543210')
    try:
        generator = MasterCardGenerator(bin_param)
        return jsonify({
            "bin": bin_param,
            "valid_format": True,
            "message": "BIN format is valid for MasterCard generation"
        })
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

@app.route('/generate')
def generate_cards():
    # প্যারামিটার পড়ুন
    bin_param = request.args.get('bin', '543210')
    count_param = request.args.get('count', '10')
    
    # প্যারামিটার ভ্যালিডেশন
    try:
        count = int(count_param)
        if count > 1000:
            return jsonify({"error": "Count cannot exceed 1000 per request"}), 400
        if count < 1:
            return jsonify({"error": "Count must be at least 1"}), 400
    except ValueError:
        return jsonify({"error": "Count must be a valid integer"}), 400
    
    try:
        # জেনারেটর ইনিশিয়ালাইজ করুন
        generator = MasterCardGenerator(bin_param)
        
        # কার্ড জেনারেট করুন
        cards = generator.generate_batch(count)
        
        # রেসপন্স প্রস্তুত করুন
        response = {
            "bin": bin_param,
            "count": count,
            "cards": cards,
            "generated_at": datetime.datetime.now().isoformat(),
            "note": "These are randomly generated cards for testing format only. They are not valid for transactions."
        }
        
        return jsonify(response)
    
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500

# Bulk generate endpoint (POST method)
@app.route('/bulk-generate', methods=['POST'])
def bulk_generate():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
        
        bin_param = data.get('bin', '543210')
        count = data.get('count', 10)
        
        if count > 100:
            return jsonify({"error": "Count cannot exceed 100 for POST requests"}), 400
        
        generator = MasterCardGenerator(bin_param)
        cards = generator.generate_batch(count)
        
        return jsonify({
            "bin": bin_param,
            "count": count,
            "cards": cards
        })
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)