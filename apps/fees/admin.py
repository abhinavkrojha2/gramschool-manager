from django.contrib import admin

from .models import FeePayment, FeeStructure


@admin.register(FeeStructure)
class FeeStructureAdmin(admin.ModelAdmin):
    list_display = ('school_class', 'monthly_tuition_fee', 'admission_fee', 'updated_at')


@admin.register(FeePayment)
class FeePaymentAdmin(admin.ModelAdmin):
    list_display = ('receipt_number', 'student', 'fee_type', 'billing_month', 'billing_year', 'amount_paid', 'payment_date')
    list_filter = ('fee_type', 'payment_mode', 'billing_year', 'payment_date')
    search_fields = ('receipt_number', 'student__full_name', 'student__admission_number')
