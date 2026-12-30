from django.urls import path

from . import views

app_name = 'fees'

urlpatterns = [
    path('', views.fee_list, name='list'),
    path('collect/', views.fee_collect, name='collect'),
    path('receipt/<int:pk>/', views.fee_receipt, name='receipt'),
    path('structure/', views.fee_structure_view, name='structure'),
    path('due/', views.fee_due_report, name='due'),
    path('export-csv/', views.fee_export_csv, name='export_csv'),
]
