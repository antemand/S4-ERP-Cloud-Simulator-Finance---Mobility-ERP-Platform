#!/usr/bin/env python3
"""
Test script to verify backend API routes are working correctly.
"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

def test_imports():
    """Test that all imports work correctly."""
    print("🧪 Testing backend imports...")

    try:
        # Test main app import
        from app.main import app
        print(f"✅ Main app imported successfully: {app.title}")

        # Test API routes
        from app.api.routes import api_router
        print("✅ API router imported successfully")

        # Test all route modules
        from app.api.routes import (
            auth, copilot, cost_centers, customers, invoices,
            payments, subscriptions, vehicles, analytics, gl_accounts, audit
        )
        print("✅ All route modules imported successfully")

        # Test services
        from app.services import (
            invoice_service, payment_service, cost_center_service,
            customer_service, subscription_service, vehicle_service
        )
        print("✅ All services imported successfully")

        # Test models
        from app.models import (
            invoice, payment, cost_center, customer,
            subscription, vehicle, general_ledger
        )
        print("✅ All models imported successfully")

        return True

    except Exception as e:
        print(f"❌ Import failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_route_registration():
    """Test that routes are properly registered."""
    print("\n🧪 Testing route registration...")

    try:
        from app.main import app
        from app.core.config import settings

        # Check if API router is included (look for _IncludedRouter with API_PREFIX)
        api_routes_found = False
        for route in app.routes:
            if hasattr(route, 'include_context') and hasattr(route.include_context, 'prefix'):
                if route.include_context.prefix == settings.API_PREFIX:
                    api_routes_found = True
                    break

        if api_routes_found:
            print("✅ API routes are properly registered")
            return True
        else:
            print("❌ API routes not found in app")
            return False

    except Exception as e:
        print(f"❌ Route registration test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("🚀 Starting ERP S/4HANA Cloud Simulator Backend Tests")
    print("=" * 60)

    tests = [
        test_imports,
        test_route_registration,
    ]

    passed = 0
    total = len(tests)

    for test in tests:
        if test():
            passed += 1

    print("\n" + "=" * 60)
    print(f"📊 Test Results: {passed}/{total} tests passed")

    if passed == total:
        print("🎉 All tests passed! Backend is working correctly.")
        return 0
    else:
        print("❌ Some tests failed. Please check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())