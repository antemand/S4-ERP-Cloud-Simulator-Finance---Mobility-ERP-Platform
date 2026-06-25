#!/usr/bin/env python3
"""
Test script to verify all API endpoints are properly registered.
"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

def test_api_endpoints():
    """Test that all API endpoints are properly registered."""
    print("🧪 Testing API endpoints...")

    try:
        from app.main import app
        from app.api.routes import api_router
        from app.core.config import settings

        # Get all routes from the API router (handle _IncludedRouter objects)
        api_routes = []
        for route in api_router.routes:
            if hasattr(route, 'include_context') and hasattr(route.include_context, 'prefix'):
                prefix = route.include_context.prefix
                # Get the actual routes from the included router
                included_router = route.original_router
                for sub_route in included_router.routes:
                    if hasattr(sub_route, 'path') and hasattr(sub_route, 'methods'):
                        full_path = f"{prefix}{sub_route.path}"
                        api_routes.append(f"{full_path} [{', '.join(sub_route.methods)}]")

        print(f"✅ Found {len(api_routes)} API endpoints:")
        for route in sorted(api_routes):
            print(f"   {route}")

        # Check for critical endpoints
        critical_endpoints = [
            '/invoices',
            '/payments',
            '/cost-centers',
            '/customers',
            '/subscriptions',
            '/vehicles'
        ]

        missing = []
        for endpoint in critical_endpoints:
            if not any(endpoint in route for route in api_routes):
                missing.append(endpoint)

        if missing:
            print(f"❌ Missing critical endpoints: {missing}")
            return False
        else:
            print("✅ All critical endpoints are present")
            return True

    except Exception as e:
        print(f"❌ API endpoint test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_services():
    """Test that all services can be instantiated."""
    print("\n🧪 Testing service instantiation...")

    try:
        # Mock database session for testing
        class MockSession:
            def query(self, *args, **kwargs): return self
            def filter(self, *args, **kwargs): return self
            def first(self): return None
            def all(self): return []
            def add(self, *args, **kwargs): pass
            def flush(self): pass
            def commit(self): pass
            def rollback(self): pass
            def close(self): pass
            def options(self, *args, **kwargs): return self
            def offset(self, *args, **kwargs): return self
            def limit(self, *args, **kwargs): return self
            def order_by(self, *args, **kwargs): return self
            def count(self): return 0

        from app.services.invoice_service import InvoiceService
        from app.services.payment_service import PaymentService
        from app.services.cost_center_service import CostCenterService
        from app.services.customer_service import CustomerService
        from app.services.subscription_service import SubscriptionService
        from app.services.vehicle_service import VehicleService

        services = [
            InvoiceService(MockSession()),
            PaymentService(MockSession()),
            CostCenterService(MockSession()),
            CustomerService(MockSession()),
            SubscriptionService(MockSession()),
            VehicleService(MockSession())
        ]

        print("✅ All services instantiated successfully")
        return True

    except Exception as e:
        print(f"❌ Service instantiation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests."""
    print("🚀 Starting ERP S/4HANA Cloud Simulator API Tests")
    print("=" * 60)

    tests = [
        test_api_endpoints,
        test_services,
    ]

    passed = 0
    total = len(tests)

    for test in tests:
        if test():
            passed += 1

    print("\n" + "=" * 60)
    print(f"📊 Test Results: {passed}/{total} tests passed")

    if passed == total:
        print("🎉 All tests passed! API is working correctly.")
        return 0
    else:
        print("❌ Some tests failed. Please check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())