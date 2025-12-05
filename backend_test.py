import requests
import sys
import json
from datetime import datetime
import time

class RealEstateChatTester:
    def __init__(self, base_url="https://homebot-agent.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        })

    def test_api_health(self):
        """Test basic API connectivity"""
        try:
            response = requests.get(f"{self.api_url}/", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            if success:
                details += f", Response: {response.json()}"
            self.log_test("API Health Check", success, details)
            return success
        except Exception as e:
            self.log_test("API Health Check", False, str(e))
            return False

    def test_chat_start(self):
        """Test POST /api/chat/start endpoint"""
        try:
            # Test without session_id
            response = requests.post(f"{self.api_url}/chat/start", timeout=15)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                required_fields = ['session_id', 'message', 'state']
                missing_fields = [field for field in required_fields if field not in data]
                
                if missing_fields:
                    success = False
                    details = f"Missing fields: {missing_fields}"
                else:
                    self.session_id = data['session_id']
                    details = f"Session ID: {self.session_id[:20]}..., Message length: {len(data['message'])}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text[:200]}"
            
            self.log_test("Chat Start Endpoint", success, details)
            return success
        except Exception as e:
            self.log_test("Chat Start Endpoint", False, str(e))
            return False

    def test_chat_message(self, message, expected_keywords=None):
        """Test POST /api/chat endpoint"""
        if not self.session_id:
            self.log_test("Chat Message Test", False, "No session ID available")
            return False
        
        try:
            payload = {
                "session_id": self.session_id,
                "message": message
            }
            response = requests.post(f"{self.api_url}/chat", json=payload, timeout=20)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                required_fields = ['response', 'state', 'collected_data', 'is_complete']
                missing_fields = [field for field in required_fields if field not in data]
                
                if missing_fields:
                    success = False
                    details = f"Missing fields: {missing_fields}"
                else:
                    details = f"Response length: {len(data['response'])}, State: {data['state']}"
                    if expected_keywords:
                        response_lower = data['response'].lower()
                        found_keywords = [kw for kw in expected_keywords if kw.lower() in response_lower]
                        if not found_keywords:
                            details += f", Expected keywords not found: {expected_keywords}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text[:200]}"
            
            self.log_test(f"Chat Message: '{message[:30]}...'", success, details)
            return success, response.json() if success else {}
        except Exception as e:
            self.log_test(f"Chat Message: '{message[:30]}...'", False, str(e))
            return False, {}

    def test_buyer_flow(self):
        """Test complete buyer conversation flow"""
        print("\n🏠 Testing Buyer Flow...")
        
        # Start new session for buyer flow
        if not self.test_chat_start():
            return False
        
        # Simulate buyer conversation
        buyer_messages = [
            ("I'm looking to buy a house", ["buy", "name"]),
            ("John Smith", ["email"]),
            ("john.smith@email.com", ["phone"]),
            ("555-123-4567", ["location", "area"]),
            ("Downtown area", ["price", "budget"]),
            ("$300,000 to $400,000", ["bedroom", "feature"]),
            ("3 bedrooms, 2 bathrooms", ["timeline", "when"]),
            ("Within 6 months", ["financing", "finance"]),
            ("Pre-approved for mortgage", ["wishlist", "nice"]),
            ("Pool would be nice", ["contact", "prefer"])
        ]
        
        for message, expected_keywords in buyer_messages:
            success, response_data = self.test_chat_message(message, expected_keywords)
            if not success:
                return False
            time.sleep(1)  # Brief pause between messages
        
        return True

    def test_seller_flow(self):
        """Test complete seller conversation flow"""
        print("\n💰 Testing Seller Flow...")
        
        # Start new session for seller flow
        if not self.test_chat_start():
            return False
        
        # Simulate seller conversation
        seller_messages = [
            ("I want to sell my home", ["sell", "name"]),
            ("Jane Doe", ["email"]),
            ("jane.doe@email.com", ["phone"]),
            ("555-987-6543", ["address", "property"]),
            ("123 Main Street", ["type", "home"]),
            ("Single family home", ["timeline", "when"]),
            ("ASAP", ["feature", "upgrade"]),
            ("Recently renovated kitchen", ["concern", "issue"]),
            ("None", ["contact", "prefer"])
        ]
        
        for message, expected_keywords in seller_messages:
            success, response_data = self.test_chat_message(message, expected_keywords)
            if not success:
                return False
            time.sleep(1)  # Brief pause between messages
        
        return True

    def test_leads_endpoints(self):
        """Test leads management endpoints"""
        print("\n📊 Testing Leads Endpoints...")
        
        # Test get leads
        try:
            response = requests.get(f"{self.api_url}/leads", timeout=10)
            success = response.status_code == 200
            if success:
                leads = response.json()
                details = f"Found {len(leads)} leads"
            else:
                details = f"Status: {response.status_code}"
            self.log_test("Get Leads", success, details)
        except Exception as e:
            self.log_test("Get Leads", False, str(e))
            return False

        # Test get stats
        try:
            response = requests.get(f"{self.api_url}/leads/stats/summary", timeout=10)
            success = response.status_code == 200
            if success:
                stats = response.json()
                required_fields = ['total', 'buyers', 'sellers', 'new']
                missing_fields = [field for field in required_fields if field not in stats]
                if missing_fields:
                    success = False
                    details = f"Missing stats fields: {missing_fields}"
                else:
                    details = f"Stats: {stats}"
            else:
                details = f"Status: {response.status_code}"
            self.log_test("Get Lead Stats", success, details)
        except Exception as e:
            self.log_test("Get Lead Stats", False, str(e))
            return False

        return True

    def run_all_tests(self):
        """Run comprehensive test suite"""
        print("🚀 Starting Real Estate Chat API Tests...")
        print(f"Testing against: {self.base_url}")
        print("=" * 60)
        
        # Basic connectivity
        if not self.test_api_health():
            print("❌ API is not accessible. Stopping tests.")
            return False
        
        # Chat functionality
        if not self.test_chat_start():
            print("❌ Chat start failed. Stopping tests.")
            return False
        
        # Test basic chat message
        self.test_chat_message("Hello", ["buy", "sell", "looking"])
        
        # Test conversation flows
        self.test_buyer_flow()
        self.test_seller_flow()
        
        # Test leads endpoints
        self.test_leads_endpoints()
        
        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"Success Rate: {success_rate:.1f}%")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return True
        else:
            print("⚠️  Some tests failed. Check the details above.")
            return False

def main():
    tester = RealEstateChatTester()
    success = tester.run_all_tests()
    
    # Save detailed results
    with open('/app/backend_test_results.json', 'w') as f:
        json.dump({
            'summary': {
                'total_tests': tester.tests_run,
                'passed_tests': tester.tests_passed,
                'success_rate': (tester.tests_passed / tester.tests_run * 100) if tester.tests_run > 0 else 0,
                'timestamp': datetime.now().isoformat()
            },
            'detailed_results': tester.test_results
        }, f, indent=2)
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())