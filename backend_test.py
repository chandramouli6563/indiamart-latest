#!/usr/bin/env python3
"""
Backend API Testing for IndiaMART-style Marketplace - Phase 1 Implementation
Tests: Product API with Seller Details, Address Management, Product Creation, Existing APIs
"""

import requests
import json
import sys
from typing import Dict, Any, Optional

# Backend URL - using localhost since external URL not accessible
BASE_URL = "http://localhost:8001/api"

# Test credentials from review request
BUYER_CREDENTIALS = {"email": "buyer@test.com", "password": "password123"}
SELLER_CREDENTIALS = {"email": "seller@test.com", "password": "password123"}
SELLER2_CREDENTIALS = {"email": "seller2@test.com", "password": "password123"}

class APITester:
    def __init__(self):
        self.session = requests.Session()
        self.buyer_token = None
        self.seller_token = None
        self.seller2_token = None
        self.test_results = []
        
    def log_result(self, test_name: str, success: bool, message: str, details: Any = None):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {message}")
        if details and not success:
            print(f"   Details: {details}")
        self.test_results.append({
            "test": test_name,
            "success": success,
            "message": message,
            "details": details
        })
    
    def make_request(self, method: str, endpoint: str, token: str = None, **kwargs) -> requests.Response:
        """Make API request with optional authentication"""
        url = f"{BASE_URL}{endpoint}"
        headers = kwargs.get('headers', {})
        
        if token:
            headers['Authorization'] = f"Bearer {token}"
        
        kwargs['headers'] = headers
        
        try:
            response = self.session.request(method, url, **kwargs)
            return response
        except Exception as e:
            print(f"Request failed: {e}")
            raise
    
    def authenticate_users(self) -> bool:
        """Authenticate all test users"""
        print("\n=== AUTHENTICATION TESTS ===")
        
        # Test buyer login
        try:
            response = self.make_request("POST", "/auth/login", json=BUYER_CREDENTIALS)
            if response.status_code == 200:
                data = response.json()
                self.buyer_token = data.get('access_token')
                self.log_result("Buyer Login", True, f"Authenticated as {data.get('user', {}).get('email')}")
            else:
                self.log_result("Buyer Login", False, f"Status: {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_result("Buyer Login", False, f"Exception: {str(e)}")
            return False
        
        # Test seller login
        try:
            response = self.make_request("POST", "/auth/login", json=SELLER_CREDENTIALS)
            if response.status_code == 200:
                data = response.json()
                self.seller_token = data.get('access_token')
                self.log_result("Seller Login", True, f"Authenticated as {data.get('user', {}).get('email')}")
            else:
                self.log_result("Seller Login", False, f"Status: {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_result("Seller Login", False, f"Exception: {str(e)}")
            return False
        
        return True
    
    def test_products_with_seller_details(self):
        """Test GET /api/products includes seller details"""
        print("\n=== PRODUCT API WITH SELLER DETAILS TESTS ===")
        
        try:
            response = self.make_request("GET", "/products")
            if response.status_code == 200:
                products = response.json()
                
                if not products:
                    self.log_result("Products List", False, "No products found")
                    return
                
                # Check if products have seller details
                samsung_tv_found = False
                seller_details_count = 0
                
                for product in products:
                    # Check for seller fields
                    has_seller_name = 'seller_name' in product and product['seller_name']
                    has_seller_phone = 'seller_phone' in product and product['seller_phone']
                    has_seller_email = 'seller_email' in product and product['seller_email']
                    
                    if has_seller_name and has_seller_phone and has_seller_email:
                        seller_details_count += 1
                    
                    # Check for Samsung Smart TV with specific seller details
                    if 'Samsung' in product.get('title', '') and 'TV' in product.get('title', ''):
                        samsung_tv_found = True
                        expected_seller = "Ramesh Electronics"
                        expected_phone = "+91 9876543210"
                        expected_email = "seller@test.com"
                        
                        if (product.get('seller_name') == expected_seller and 
                            product.get('seller_phone') == expected_phone and 
                            product.get('seller_email') == expected_email):
                            self.log_result("Samsung TV Seller Details", True, 
                                          f"Correct seller details: {expected_seller}, {expected_phone}, {expected_email}")
                        else:
                            self.log_result("Samsung TV Seller Details", False, 
                                          f"Expected: {expected_seller}, {expected_phone}, {expected_email}. "
                                          f"Got: {product.get('seller_name')}, {product.get('seller_phone')}, {product.get('seller_email')}")
                
                self.log_result("Products with Seller Details", 
                              seller_details_count == len(products),
                              f"{seller_details_count}/{len(products)} products have complete seller details")
                
                if not samsung_tv_found:
                    self.log_result("Samsung TV Found", False, "Samsung Smart TV product not found")
                
            else:
                self.log_result("Products List", False, f"Status: {response.status_code}", response.text)
        
        except Exception as e:
            self.log_result("Products API Test", False, f"Exception: {str(e)}")
    
    def test_address_management(self):
        """Test Address CRUD operations"""
        print("\n=== ADDRESS MANAGEMENT API TESTS ===")
        
        if not self.buyer_token:
            self.log_result("Address Tests", False, "No buyer token available")
            return
        
        # Test GET /api/address (should be empty initially)
        try:
            response = self.make_request("GET", "/address", token=self.buyer_token)
            if response.status_code == 200:
                addresses = response.json()
                self.log_result("Get Empty Addresses", True, f"Initial addresses: {len(addresses)} (expected: 0)")
            else:
                self.log_result("Get Empty Addresses", False, f"Status: {response.status_code}", response.text)
                return
        except Exception as e:
            self.log_result("Get Empty Addresses", False, f"Exception: {str(e)}")
            return
        
        # Test POST /api/address - Create first address
        address_data = {
            "name": "John Doe",
            "phone": "9876543210",
            "street": "123 Main Street",
            "city": "Mumbai",
            "state": "Maharashtra",
            "pincode": "400001",
            "country": "India",
            "is_default": True
        }
        
        created_address_id = None
        try:
            response = self.make_request("POST", "/address", token=self.buyer_token, json=address_data)
            if response.status_code == 200:
                created_address = response.json()
                created_address_id = created_address.get('id')
                self.log_result("Create Address", True, f"Created address with ID: {created_address_id}")
                
                # Verify all fields
                for key, value in address_data.items():
                    if created_address.get(key) != value:
                        self.log_result("Address Field Verification", False, 
                                      f"Field {key}: expected {value}, got {created_address.get(key)}")
                        break
                else:
                    self.log_result("Address Field Verification", True, "All fields match")
            else:
                self.log_result("Create Address", False, f"Status: {response.status_code}", response.text)
                return
        except Exception as e:
            self.log_result("Create Address", False, f"Exception: {str(e)}")
            return
        
        # Test GET /api/address again (should return the created address)
        try:
            response = self.make_request("GET", "/address", token=self.buyer_token)
            if response.status_code == 200:
                addresses = response.json()
                if len(addresses) == 1 and addresses[0].get('id') == created_address_id:
                    self.log_result("Get Created Address", True, f"Found 1 address with correct ID")
                else:
                    self.log_result("Get Created Address", False, f"Expected 1 address, got {len(addresses)}")
            else:
                self.log_result("Get Created Address", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Get Created Address", False, f"Exception: {str(e)}")
        
        # Test POST /api/address - Create second address (non-default)
        address_data2 = {
            "name": "Jane Smith",
            "phone": "9876543211",
            "street": "456 Oak Avenue",
            "city": "Delhi",
            "state": "Delhi",
            "pincode": "110001",
            "country": "India",
            "is_default": False
        }
        
        second_address_id = None
        try:
            response = self.make_request("POST", "/address", token=self.buyer_token, json=address_data2)
            if response.status_code == 200:
                second_address = response.json()
                second_address_id = second_address.get('id')
                self.log_result("Create Second Address", True, f"Created second address with ID: {second_address_id}")
            else:
                self.log_result("Create Second Address", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Create Second Address", False, f"Exception: {str(e)}")
        
        # Test PUT /api/address/{address_id} - Update address
        if created_address_id:
            update_data = {
                "name": "John Doe Updated",
                "phone": "9876543299",
                "street": "123 Main Street Updated",
                "city": "Mumbai",
                "state": "Maharashtra", 
                "pincode": "400002",
                "country": "India",
                "is_default": True
            }
            
            try:
                response = self.make_request("PUT", f"/address/{created_address_id}", 
                                           token=self.buyer_token, json=update_data)
                if response.status_code == 200:
                    updated_address = response.json()
                    if updated_address.get('name') == "John Doe Updated":
                        self.log_result("Update Address", True, "Address updated successfully")
                    else:
                        self.log_result("Update Address", False, "Address not updated properly")
                else:
                    self.log_result("Update Address", False, f"Status: {response.status_code}", response.text)
            except Exception as e:
                self.log_result("Update Address", False, f"Exception: {str(e)}")
        
        # Test DELETE /api/address/{address_id} - Delete address
        if second_address_id:
            try:
                response = self.make_request("DELETE", f"/address/{second_address_id}", token=self.buyer_token)
                if response.status_code == 200:
                    self.log_result("Delete Address", True, "Address deleted successfully")
                    
                    # Verify deletion
                    response = self.make_request("GET", "/address", token=self.buyer_token)
                    if response.status_code == 200:
                        addresses = response.json()
                        if len(addresses) == 1:
                            self.log_result("Verify Address Deletion", True, "Only 1 address remains after deletion")
                        else:
                            self.log_result("Verify Address Deletion", False, f"Expected 1 address, got {len(addresses)}")
                else:
                    self.log_result("Delete Address", False, f"Status: {response.status_code}", response.text)
            except Exception as e:
                self.log_result("Delete Address", False, f"Exception: {str(e)}")
    
    def test_product_creation_with_auto_seller(self):
        """Test POST /api/products with auto-populated seller details"""
        print("\n=== PRODUCT CREATION WITH AUTO-SELLER DETAILS TESTS ===")
        
        if not self.seller_token:
            self.log_result("Product Creation Tests", False, "No seller token available")
            return
        
        # First, get categories to use a valid category_id
        try:
            response = self.make_request("GET", "/categories")
            if response.status_code == 200:
                categories = response.json()
                if not categories:
                    self.log_result("Get Categories for Product", False, "No categories found")
                    return
                first_category_id = categories[0].get('id')
                self.log_result("Get Categories for Product", True, f"Using category ID: {first_category_id}")
            else:
                self.log_result("Get Categories for Product", False, f"Status: {response.status_code}")
                return
        except Exception as e:
            self.log_result("Get Categories for Product", False, f"Exception: {str(e)}")
            return
        
        # Test POST /api/products
        product_data = {
            "title": "Test Product",
            "description": "Test product description",
            "images": [],
            "price": 1999.00,
            "moq": 1,
            "unit": "piece",
            "category_id": first_category_id,
            "specs": {"Brand": "Test"},
            "tags": ["test"],
            "stock": 10
        }
        
        try:
            response = self.make_request("POST", "/products", token=self.seller_token, json=product_data)
            if response.status_code == 200:
                created_product = response.json()
                
                # Verify auto-populated seller details
                expected_seller_name = "Ramesh Electronics"
                expected_seller_phone = "+91 9876543210"
                expected_seller_email = "seller@test.com"
                
                seller_name_match = created_product.get('seller_name') == expected_seller_name
                seller_phone_match = created_product.get('seller_phone') == expected_seller_phone
                seller_email_match = created_product.get('seller_email') == expected_seller_email
                
                if seller_name_match and seller_phone_match and seller_email_match:
                    self.log_result("Product Creation Auto-Seller", True, 
                                  f"Seller details auto-populated correctly: {expected_seller_name}, {expected_seller_phone}, {expected_seller_email}")
                else:
                    self.log_result("Product Creation Auto-Seller", False, 
                                  f"Expected: {expected_seller_name}, {expected_seller_phone}, {expected_seller_email}. "
                                  f"Got: {created_product.get('seller_name')}, {created_product.get('seller_phone')}, {created_product.get('seller_email')}")
                
                # Verify other product fields
                if created_product.get('title') == product_data['title']:
                    self.log_result("Product Creation Fields", True, "Product fields created correctly")
                else:
                    self.log_result("Product Creation Fields", False, "Product fields not created correctly")
                    
            else:
                self.log_result("Product Creation", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Product Creation", False, f"Exception: {str(e)}")
    
    def test_existing_apis(self):
        """Test that existing APIs still work"""
        print("\n=== EXISTING API COMPATIBILITY TESTS ===")
        
        # Test GET /api/products
        try:
            response = self.make_request("GET", "/products")
            if response.status_code == 200:
                products = response.json()
                self.log_result("GET /api/products", True, f"Returns {len(products)} products")
            else:
                self.log_result("GET /api/products", False, f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("GET /api/products", False, f"Exception: {str(e)}")
        
        # Test GET /api/products/{product_id}
        try:
            # First get a product ID
            response = self.make_request("GET", "/products")
            if response.status_code == 200:
                products = response.json()
                if products:
                    product_id = products[0].get('id')
                    response = self.make_request("GET", f"/products/{product_id}")
                    if response.status_code == 200:
                        product = response.json()
                        self.log_result("GET /api/products/{id}", True, f"Returns product: {product.get('title')}")
                    else:
                        self.log_result("GET /api/products/{id}", False, f"Status: {response.status_code}")
                else:
                    self.log_result("GET /api/products/{id}", False, "No products to test with")
        except Exception as e:
            self.log_result("GET /api/products/{id}", False, f"Exception: {str(e)}")
        
        # Test GET /api/categories
        try:
            response = self.make_request("GET", "/categories")
            if response.status_code == 200:
                categories = response.json()
                self.log_result("GET /api/categories", True, f"Returns {len(categories)} categories")
            else:
                self.log_result("GET /api/categories", False, f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("GET /api/categories", False, f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting Backend API Tests for Phase 1 Implementation")
        print(f"Testing against: {BASE_URL}")
        
        # Authenticate users first
        if not self.authenticate_users():
            print("❌ Authentication failed. Cannot proceed with tests.")
            return False
        
        # Run all test suites
        self.test_products_with_seller_details()
        self.test_address_management()
        self.test_product_creation_with_auto_seller()
        self.test_existing_apis()
        
        # Summary
        print("\n" + "="*60)
        print("📊 TEST SUMMARY")
        print("="*60)
        
        passed = sum(1 for result in self.test_results if result['success'])
        total = len(self.test_results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total)*100:.1f}%")
        
        # List failed tests
        failed_tests = [result for result in self.test_results if not result['success']]
        if failed_tests:
            print("\n❌ FAILED TESTS:")
            for test in failed_tests:
                print(f"  - {test['test']}: {test['message']}")
        
        return len(failed_tests) == 0

if __name__ == "__main__":
    tester = APITester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)