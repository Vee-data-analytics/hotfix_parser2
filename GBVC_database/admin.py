from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Business, ProductionData, BushClearing, CharcoalProduction, CharcoalSales,
    EarthBurningMethod, FirewoodProduction, FirewoodSales, BiocharProduction,
    CropFarming, LandRestoration,CropHarvest, CropSale, Crop, Activity, Input, Pest, Disease,
    Client,HerbicideApplication,
    BiocharSales, BriquetteProduction, BriquetteSales, AnimalFeedProduction,
    AnimalFeedSales, PotatoProduction, PotatoSales, ImpactComment, SafetyEquipment
)
from django.urls import reverse
from django.db.models import Sum
from django.contrib.auth.admin import UserAdmin
from .models import Business

from import_export.admin import ImportExportModelAdmin, ImportExportMixin
from .resource import ProductionDataResource, GBVCProductionDataResource

from .models import ServiceProviderAgreement

@admin.register(ServiceProviderAgreement)
class ServiceProviderAgreementAdmin(admin.ModelAdmin):
    list_display = ('user', 'user_agreement', 'privacy_policy', 'terms_of_service', 
                   'all_agreements_signed', 'created_at')
    list_filter = ('user_agreement', 'privacy_policy', 'terms_of_service', 
                  'created_at', 'updated_at')
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('created_at', 'updated_at', 'user_agreement_date', 
                      'privacy_policy_date', 'terms_of_service_date',
                      'user_agreement_ip', 'privacy_policy_ip', 'terms_of_service_ip')
    
    fieldsets = (
        ('User', {
            'fields': ('user',)
        }),
        ('Agreements', {
            'fields': (
                ('user_agreement', 'user_agreement_date', 'user_agreement_ip'),
                ('privacy_policy', 'privacy_policy_date', 'privacy_policy_ip'),
                ('terms_of_service', 'terms_of_service_date', 'terms_of_service_ip'),
            )
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
        }),
    )


# admin.py
class AgreementStatsAdmin(admin.ModelAdmin):
    change_list_template = 'admin/agreement_stats.html'
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        total_users = Business.objects.count()
        signed_agreements = ServiceProviderAgreement.objects.filter(
            user_agreement=True,
            privacy_policy=True,
            terms_of_service=True
        ).count()
        
        extra_context['stats'] = {
            'total_users': total_users,
            'signed': signed_agreements,
            'unsigned': total_users - signed_agreements,
            'percentage': (signed_agreements / total_users * 100) if total_users > 0 else 0
        }
        
        return super().changelist_view(request, extra_context=extra_context)


@admin.register(Business)
class BusinessAdmin(UserAdmin):
    list_display = ['email', 'name', 'province', 'cohort_name','is_active', 'date_joined']
    list_filter = ['province', 'cohort_name','is_active', 'is_staff']
    search_fields = ['email', 'name']
    ordering = ['name']
    
    # Important: Configure fieldsets for the admin
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Business Info', {'fields': ('name','cohort_name', 'province', 'phone', 'address')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'name', 'province', 'password1', 'password2'),
        }),
    )

class HerbicideApplicationInline(admin.TabularInline):
    model = HerbicideApplication
    extra = 1
    fields = ('herbicide_type', 'create_at', 'herbicide_amounts', 'additional_notes')
    autocomplete_fields = ['herbicide_type']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('herbicide_type')



class CropHarvestInline(admin.TabularInline):
    model = CropHarvest
    extra = 1
    fields = ('crop', 'quantity_kg', 'notes')
    autocomplete_fields = ['crop']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('crop')


class CropSaleInline(admin.TabularInline):
    model = CropSale
    extra = 1
    fields = ('crop', 'quantity_kg', 'revenue_rands', 'price_per_kg', 'client', 'notes')
    readonly_fields = ('price_per_kg',)
    autocomplete_fields = ['crop', 'client']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('crop', 'client')


# Main CropFarming admin
@admin.register(CropFarming)
class CropFarmingAdmin(admin.ModelAdmin):
    list_display = [
        'date', 
        'get_crops_worked', 
        'area_worked_hectares', 
        'get_total_harvested',
        'sold_produce_today',
        'get_total_sold',
        'get_total_revenue',
        'get_activities_count'
    ]
    
    list_filter = [
        'date',
        'diseases_observed',
        'which_crop',
        'activities_performed'
    ]
    
    search_fields = [
        'date',
        'which_crop__crop_type',
        'harvests__crop__crop_type',
        'sales__crop__crop_type'
    ]
    
    date_hierarchy = 'date'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('production_data', 'date', 'area_worked_hectares')
        }),
        ('Crops and Activities', {
            'fields': ('which_crop', 'activities_performed', 'inputs_applied'),
            'classes': ('collapse',)
        }),
        ('Harvest Information', {
            'fields': ('harvested_today',),
            'description': 'Specific harvest quantities are managed in the Harvests section below.'
        }),
        ('Sales Information', {
            'fields': ('sold_produce_today',),
            'description': 'Specific sale quantities and revenue are managed in the Sales section below.'
        }),
        ('Pest and Disease Monitoring', {
            'fields': (
                'pests_observed', 'pests_identified',
                'diseases_observed', 'diseases_identified'
            ),
            'classes': ('collapse',)
        }),
    )
    
    filter_horizontal = [
        'which_crop', 
        'activities_performed', 
        'inputs_applied',
        'pests_identified', 
        'diseases_identified'
    ]
    
    inlines = [CropHarvestInline, CropSaleInline]
    
    # Custom methods for list display
    def get_crops_worked(self, obj):
        crops = obj.which_crop.all()[:3]
        crop_names = [crop.crop_type for crop in crops]
        display = ", ".join(crop_names)
        if obj.which_crop.count() > 3:
            display += f" (+{obj.which_crop.count() - 3} more)"
        return display
    get_crops_worked.short_description = 'Crops Worked'
    
    def get_total_harvested(self, obj):
        total = obj.total_harvested_kg
        if total > 0:
            return format_html('<span style="color: green; font-weight: bold;">{} kg</span>', total)
        return '-'
    get_total_harvested.short_description = 'Total Harvested'
    
    def get_total_sold(self, obj):
        total = obj.total_sold_kg
        if total > 0:
            return format_html('<span style="color: blue; font-weight: bold;">{} kg</span>', total)
        return '-'
    get_total_sold.short_description = 'Total Sold'
    
    def get_total_revenue(self, obj):
        total = obj.total_revenue
        if total > 0:
            return format_html('<span style="color: darkgreen; font-weight: bold;">R {}</span>', total)
        return '-'
    get_total_revenue.short_description = 'Total Revenue'
    
    def get_activities_count(self, obj):
        count = obj.activities_performed.count()
        return f"{count} activities"
    get_activities_count.short_description = 'Activities'
    
    # Custom queryset optimization
    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related(
            'which_crop',
            'activities_performed',
            'harvests__crop',
            'sales__crop',
            'sales__client'
        )
    
    # Custom actions
    actions = ['mark_as_harvested', 'mark_as_sold', 'export_summary']
    
    def mark_as_harvested(self, request, queryset):
        updated = queryset.update(harvested_today=True)
        self.message_user(request, f'{updated} records marked as harvested.')
    mark_as_harvested.short_description = 'Mark selected records as harvested'
    
    def mark_as_sold(self, request, queryset):
        updated = queryset.update(sold_produce_today=True)
        self.message_user(request, f'{updated} records marked as sold.')
    mark_as_sold.short_description = 'Mark selected records as sold'




# CropHarvest admin
@admin.register(CropHarvest)
class CropHarvestAdmin(admin.ModelAdmin):
    list_display = [
        'get_date',
        'crop',
        'quantity_kg',
        'get_crop_farming_link',
        'notes_preview'
    ]
    
    list_filter = [
        'crop_farming__date',
        'crop',
    ]
    
    search_fields = [
        'crop__crop_type',
        'crop_farming__date',
        'notes'
    ]
    
    autocomplete_fields = ['crop_farming', 'crop']
    
    date_hierarchy = 'crop_farming__date'
    
    def get_date(self, obj):
        return obj.crop_farming.date
    get_date.short_description = 'Date'
    get_date.admin_order_field = 'crop_farming__date'
    
    def get_crop_farming_link(self, obj):
        url = reverse('admin:GBVC_database_cropfarming_change', args=[obj.crop_farming.pk])
        return format_html('<a href="{}">View Farming Record</a>', url)
    get_crop_farming_link.short_description = 'Farming Record'
    
    def notes_preview(self, obj):
        if obj.notes:
            return obj.notes[:50] + "..." if len(obj.notes) > 50 else obj.notes
        return '-'
    notes_preview.short_description = 'Notes'


# CropSale admin
@admin.register(CropSale)
class CropSaleAdmin(admin.ModelAdmin):
    list_display = [
        'get_date',
        'crop',
        'quantity_kg',
        'revenue_rands',
        'price_per_kg',
        'client',
        'get_crop_farming_link'
    ]
    
    list_filter = [
        'crop_farming__date',
        'crop',
        'client',
        'crop_farming__sold_produce_today'
    ]
    
    search_fields = [
        'crop__crop_type',
        'client__name',
        'crop_farming__date',
        'notes'
    ]
    
    autocomplete_fields = ['crop_farming', 'crop', 'client']
    
    date_hierarchy = 'crop_farming__date'
    
    readonly_fields = ['price_per_kg']
    
    def get_date(self, obj):
        return obj.crop_farming.date
    get_date.short_description = 'Date'
    get_date.admin_order_field = 'crop_farming__date'
    
    def get_crop_farming_link(self, obj):
       url = reverse('admin:GBVC_database_cropfarming_change', args=[obj.crop_farming.pk])
       return format_html('<a href="{}">View Farming Record</a>', url)
    get_crop_farming_link.short_description = 'Farming Record'



# Supporting model admins
@admin.register(Crop)
class CropAdmin(admin.ModelAdmin):
    list_display = ['crop_type', 'get_total_harvested', 'get_total_sold', 'get_avg_price']
    search_fields = ['crop_type']
    ordering = ['crop_type']
    
    def get_total_harvested(self, obj):
        total = CropHarvest.objects.filter(crop=obj).aggregate(
            total=Sum('quantity_kg')
        )['total'] or 0
        return f"{total} kg"
    get_total_harvested.short_description = 'Total Harvested'
    
    def get_total_sold(self, obj):
        total = CropSale.objects.filter(crop=obj).aggregate(
            total=Sum('quantity_kg')
        )['total'] or 0
        return f"{total} kg"
    get_total_sold.short_description = 'Total Sold'
    
    def get_avg_price(self, obj):
        from django.db.models import Avg
        avg_price = CropSale.objects.filter(crop=obj).aggregate(
            avg=Avg('price_per_kg')
        )['avg']
        if avg_price:
            return f"R {avg_price:.2f}/kg"
        return '-'
    get_avg_price.short_description = 'Avg Price'


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ['name', 'get_usage_count']
    search_fields = ['name']
    ordering = ['name']
    
    def get_usage_count(self, obj):
        count = obj.cropfarming_set.count()
        return f"{count} times"
    get_usage_count.short_description = 'Used'


@admin.register(Input)
class InputAdmin(admin.ModelAdmin):
    list_display = ['name', 'get_usage_count']
    search_fields = ['name']
    ordering = ['name']
    
    def get_usage_count(self, obj):
        count = obj.cropfarming_set.count()
        return f"{count} times"
    get_usage_count.short_description = 'Used'


@admin.register(Pest)
class PestAdmin(admin.ModelAdmin):
    list_display = ['name', 'get_occurrence_count']
    search_fields = ['name']
    ordering = ['name']
    
    def get_occurrence_count(self, obj):
        count = obj.cropfarming_set.count()
        return f"{count} occurrences"
    get_occurrence_count.short_description = 'Occurrences'


@admin.register(Disease)
class DiseaseAdmin(admin.ModelAdmin):
    list_display = ['name', 'get_occurrence_count']
    search_fields = ['name']
    ordering = ['name']
    
    def get_occurrence_count(self, obj):
        count = obj.cropfarming_set.count()
        return f"{count} occurrences"
    get_occurrence_count.short_description = 'Occurrences'


@admin.register(HerbicideApplication)
class HerbicideApplicationAdmin(admin.ModelAdmin):
    list_display = ['production_data__business', 'created_at', 'herbicide_amounts', 'additional_notes']
    search_fields = ['production_data__business', 'additional_notes']
    
    date_hierarchy = 'created_at'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('production_data__business')


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['name', 'client_type', 'get_total_purchases', 'get_total_spent']
    list_filter = ['client_type']
    search_fields = ['name', 'client_type']
    ordering = ['name']
    
    def get_total_purchases(self, obj):
        total = CropSale.objects.filter(client=obj).aggregate(
            total=Sum('quantity_kg')
        )['total'] or 0
        return f"{total} kg"
    get_total_purchases.short_description = 'Total Purchased'
    
    def get_total_spent(self, obj):
        total = CropSale.objects.filter(client=obj).aggregate(
            total=Sum('revenue_rands')
        )['total'] or 0
        return f"R {total}"
    get_total_spent.short_description = 'Total Spent'



class CropFarmingInline(admin.StackedInline):
    model = CropFarming
    extra = 0
    can_delete = False
    fields = ('date', 'area_worked_hectares', 'sold_produce_today')
    readonly_fields = ('date', 'area_worked_hectares', )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('production_data')

class LandRestorationInline(admin.StackedInline):  # Fixed: Now inherits from InlineModelAdmin
    model = LandRestoration
    extra = 0



class BushClearingInline(admin.StackedInline):
    model = BushClearing
    extra = 0
    can_delete = False

class CharcoalProductionInline(admin.StackedInline):
    model = CharcoalProduction
    extra = 0
    can_delete = False

class CharcoalSalesInline(admin.StackedInline):
    model = CharcoalSales
    extra = 0
    can_delete = False

class EarthBurningMethodInline(admin.StackedInline):
    model = EarthBurningMethod
    extra = 0
    can_delete = False

class FirewoodProductionInline(admin.StackedInline):
    model = FirewoodProduction
    extra = 0
    can_delete = False

class FirewoodSalesInline(admin.StackedInline):
    model = FirewoodSales
    extra = 0
    can_delete = False

class BiocharProductionInline(admin.StackedInline):
    model = BiocharProduction
    extra = 0
    can_delete = False

class BiocharSalesInline(admin.StackedInline):
    model = BiocharSales
    extra = 0
    can_delete = False

class BriquetteProductionInline(admin.StackedInline):
    model = BriquetteProduction
    extra = 0
    can_delete = False

class BriquetteSalesInline(admin.StackedInline):
    model = BriquetteSales
    extra = 0
    can_delete = False

class AnimalFeedProductionInline(admin.StackedInline):
    model = AnimalFeedProduction
    extra = 0
    can_delete = False

class AnimalFeedSalesInline(admin.StackedInline):
    model = AnimalFeedSales
    extra = 0
    can_delete = False

class PotatoProductionInline(admin.StackedInline):
    model = PotatoProduction
    extra = 0
    can_delete = False

class PotatoSalesInline(admin.StackedInline):
    model = PotatoSales
    extra = 0
    can_delete = False

class ImpactCommentInline(admin.StackedInline):
    model = ImpactComment
    extra = 0
    can_delete = False

class SafetyEquipmentInline(admin.StackedInline):
    model = SafetyEquipment
    extra = 0
    can_delete = False
    
# Register ProductionData with inlines
# Register ProductionData with inlines and import/export
@admin.register(ProductionData)
class ProductionDataAdmin(ImportExportModelAdmin):
    resource_class = GBVCProductionDataResource
    
    list_display = ('id', 'email', 'business', 'province', 'activity_date', 'activity_list', 'created_at')
    list_filter = ('province', 'business', 'activity_date', 'created_at')
    search_fields = ('email', 'business__name')
    date_hierarchy = 'activity_date'
    readonly_fields = ('created_at', 'updated_at')
    
    inlines = [
        BushClearingInline,
        CharcoalProductionInline,
        CharcoalSalesInline,
        EarthBurningMethodInline,
        FirewoodProductionInline,
        FirewoodSalesInline,
        BiocharProductionInline,
        LandRestorationInline,
        CropFarmingInline,
        BiocharSalesInline,
        BriquetteProductionInline,
        BriquetteSalesInline,
        AnimalFeedProductionInline,
        AnimalFeedSalesInline,
        PotatoProductionInline,
        PotatoSalesInline,
        ImpactCommentInline,
        SafetyEquipmentInline,
    ]
    
    def activity_list(self, obj):
        # Display activities as comma-separated list
        activities = obj.activities
        if isinstance(activities, list):
            return ", ".join(activities)
        return str(activities)
    
    activity_list.short_description = "Activities"
    
    def get_province_display(self, obj):
        return obj.get_province_display()
    
    get_province_display.short_description = "Province Name"



@admin.register(BushClearing)
class BushClearingAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'hectares', 'has_photos')
    list_filter = ('production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)
    
    def has_photos(self, obj):
        has_before = bool(obj.photo_before)
        has_after = bool(obj.photo_after)
        has_screenshot = bool(obj.screenshot)
        has_kml = bool(obj.kml_file)
        
        icons = []
        if has_before:
            icons.append('✅ Before')
        if has_after:
            icons.append('✅ After')
        if has_screenshot:
            icons.append('✅ Screenshot')
        if has_kml:
            icons.append('✅ KML')
            
        return format_html(", ".join(icons)) if icons else "❌ No photos"
    
    has_photos.short_description = "Photos/Files"



@admin.register(LandRestoration)
class LandRestorationAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'hectares_restored', 'has_photos')
    list_filter = ('production_data__province', 'production_data__business', 'erosion_control_implemented')
    search_fields = ('production_data__business__name',)
    
    def has_photos(self, obj):
        has_before = bool(obj.photo_before)
        has_after = bool(obj.photo_after)
        has_observation = bool(obj.observation_photos)
        has_kml = bool(obj.kml_file)
        
        icons = []
        if has_before:
            icons.append('✅ Before')
        if has_after:
            icons.append('✅ After')
        if has_observation:
            icons.append('✅ Observations')
        if has_kml:
            icons.append('✅ KML')
            
        return format_html(", ".join(icons)) if icons else "❌ No photos"
    
    has_photos.short_description = "Photos/Files"



@admin.register(CharcoalProduction)
class CharcoalProductionAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'performed', 'produced_kg', 'stock_kg', 'kilns_burned')
    list_filter = ('performed', 'production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)

@admin.register(CharcoalSales)
class CharcoalSalesAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'performed', 'quantity_kg', 'revenue', 'has_invoice')
    list_filter = ('performed', 'production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)
    
    def has_invoice(self, obj):
        return bool(obj.invoice)
    has_invoice.boolean = True
    has_invoice.short_description = "Invoice"

@admin.register(EarthBurningMethod)
class EarthBurningMethodAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'performed', 'produced_kg', 'has_challenges')
    list_filter = ('performed', 'production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)
    
    def has_challenges(self, obj):
        return bool(obj.challenges)
    has_challenges.boolean = True
    has_challenges.short_description = "Has Challenges"

@admin.register(FirewoodProduction)
class FirewoodProductionAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'performed', 'produced_kg', 'stock_kg')
    list_filter = ('performed', 'production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)

@admin.register(FirewoodSales)
class FirewoodSalesAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'performed', 'quantity_kg', 'revenue', 'has_invoice')
    list_filter = ('performed', 'production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)
    
    def has_invoice(self, obj):
        return bool(obj.invoice)
    has_invoice.boolean = True
    has_invoice.short_description = "Invoice"

@admin.register(BiocharProduction)
class BiocharProductionAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'performed', 'produced_kg')
    list_filter = ('performed', 'production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)

@admin.register(BiocharSales)
class BiocharSalesAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'performed', 'quantity_kg', 'revenue', 'has_invoice')
    list_filter = ('performed', 'production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)
    
    def has_invoice(self, obj):
        return bool(obj.invoice)
    has_invoice.boolean = True
    has_invoice.short_description = "Invoice"

@admin.register(BriquetteProduction)
class BriquetteProductionAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'performed', 'banana_poles_kg', 'produced_kg')
    list_filter = ('performed', 'production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)

@admin.register(BriquetteSales)
class BriquetteSalesAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'performed', 'quantity_kg', 'revenue', 'has_invoice')
    list_filter = ('performed', 'production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)
    
    def has_invoice(self, obj):
        return bool(obj.invoice)
    has_invoice.boolean = True
    has_invoice.short_description = "Invoice"

@admin.register(AnimalFeedProduction)
class AnimalFeedProductionAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'performed', 'produced_kg', 'stock_kg')
    list_filter = ('performed', 'production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)

@admin.register(AnimalFeedSales)
class AnimalFeedSalesAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'performed', 'quantity_kg', 'revenue', 'has_invoice')
    list_filter = ('performed', 'production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)
    
    def has_invoice(self, obj):
        return bool(obj.invoice)
    has_invoice.boolean = True
    has_invoice.short_description = "Invoice"

@admin.register(PotatoProduction)
class PotatoProductionAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'performed', 'produced_kg')
    list_filter = ('performed', 'production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)

@admin.register(PotatoSales)
class PotatoSalesAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'performed', 'quantity_kg', 'revenue', 'has_invoice')
    list_filter = ('performed', 'production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)
    
    def has_invoice(self, obj):
        return bool(obj.invoice)
    has_invoice.boolean = True
    has_invoice.short_description = "Invoice"

@admin.register(ImpactComment)
class ImpactCommentAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'has_non_production_reason', 'has_impact_story', 'has_other_comments')
    list_filter = ('production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name', 'non_production_reason', 'impact_story', 'other_comments')
    
    def has_non_production_reason(self, obj):
        return bool(obj.non_production_reason)
    has_non_production_reason.boolean = True
    has_non_production_reason.short_description = "Non-production reason"
    
    def has_impact_story(self, obj):
        return bool(obj.impact_story)
    has_impact_story.boolean = True
    has_impact_story.short_description = "Impact story"
    
    def has_other_comments(self, obj):
        return bool(obj.other_comments)
    has_other_comments.boolean = True
    has_other_comments.short_description = "Other comments"

@admin.register(SafetyEquipment)
class SafetyEquipmentAdmin(admin.ModelAdmin):
    list_display = ('production_data', 'has_ppe_photo')
    list_filter = ('production_data__province', 'production_data__business')
    search_fields = ('production_data__business__name',)
    
    def has_ppe_photo(self, obj):
        return bool(obj.ppe_photo)
    has_ppe_photo.boolean = True
    has_ppe_photo.short_description = "PPE Photo"