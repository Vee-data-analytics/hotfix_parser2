# Analytics Views - Complete Fixed Version
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render
from django.db.models import Count, Sum, Avg, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone
from datetime import datetime, timedelta
from collections import defaultdict, Counter
from .models import (
    Business,
    ProductionData,
    CropFarming,
    CropSale,
    HerbicideApplication,
)
from . import models
import logging
import csv
from decimal import Decimal

logger = logging.getLogger(__name__)


@login_required
def analytics_dashboard(request):
    """Main analytics dashboard view"""
    user = request.user
    is_hq = user.is_staff or user.is_superuser
    
    # Simplified business detection
    if not is_hq:
        business = user  # Changed from user_business to business
    else:
        business = None  # Changed from user_business to business

    # Get date range from request
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)  # Default last 30 days

    if request.GET.get("start_date"):
        start_date = datetime.strptime(request.GET["start_date"], "%Y-%m-%d").date()
    if request.GET.get("end_date"):
        end_date = datetime.strptime(request.GET["end_date"], "%Y-%m-%d").date()

    context = {
        "is_hq": is_hq,
        "business": business,  # Changed from user_business
        "user_business": business,  # Keep this for backwards compatibility with template
        "start_date": start_date,
        "end_date": end_date,
        "section": request.GET.get("section", "overview"),
        "sections": [
            ("crop-farming", "Crop Farming", "seedling"),
            ("charcoal", "Charcoal", "fire"),
            ("firewood", "Firewood", "tree"),
            ("land-restoration", "Land Restoration", "leaf"),
            ("livestock", "Livestock", "horse"),
            ("bush-clearing", "Bush Clearing", "cut"),
            ("briquette", "Briquettes", "cubes"),
            ("biochar", "Biochar", "flask"),
            ("herbicide", "Herbicide", "spray-can"),
        ]
    }

    return render(request, "analytics/analytics.html", context)


@login_required
def analytics_api_overview(request):
    """API endpoint for overview analytics data - isolated per business"""
    try:
        user = request.user
        
        # Determine if user is HQ or a business user
        is_hq = user.is_staff or user.is_superuser
        
        # Simplified business detection
        if not is_hq:
            user_business = user
        else:
            user_business = None

        # Get date parameters
        start_date_str = request.GET.get("start_date")
        end_date_str = request.GET.get("end_date")

        # Build production filter
        production_filter = Q()

        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                production_filter &= Q(activity_date__range=[start_date, end_date])
            except ValueError:
                return JsonResponse(
                    {"error": "Invalid date format. Use YYYY-MM-DD"}, 
                    status=400
                )

        # CRITICAL: Apply business filter for non-HQ users
        if not is_hq:
            production_filter &= Q(business=user_business)

        # Get filtered production data
        production_data = ProductionData.objects.filter(production_filter)

        # DEBUG: Log what we're querying
        print("\n" + "="*50)
        print(f"ANALYTICS OVERVIEW DEBUG")
        print(f"User Email: {user.email}")
        print(f"Is Staff: {user.is_staff} | Is Superuser: {user.is_superuser}")
        print(f"Is HQ: {is_hq}")
        print(f"Business: {user_business.name if user_business else 'ALL (HQ)'}")
        print(f"Records Found: {production_data.count()}")
        
        # Show which businesses these records belong to
        businesses_in_results = production_data.values_list('business__name', flat=True).distinct()
        print(f"Businesses in results: {list(businesses_in_results)}")
        print("="*50 + "\n")

        # Calculate overview KPIs
        total_production_kg = 0
        total_revenue = 0
        total_hectares = 0

        # Charcoal data
        charcoal_production = models.CharcoalProduction.objects.filter(
            production_data__in=production_data
        ).aggregate(total_kg=Sum("produced_kg"), stock_kg=Sum("stock_kg"))
        
        charcoal_sales = models.CharcoalSales.objects.filter(
            production_data__in=production_data
        ).aggregate(total_revenue=Sum("revenue"))

        total_production_kg += charcoal_production["total_kg"] or 0
        total_revenue += charcoal_sales["total_revenue"] or 0

        # Crop farming
        crop_farming = CropFarming.objects.filter(
            production_data__in=production_data
        ).aggregate(total_hectares=Sum("area_worked_hectares"))

        crop_sales = CropSale.objects.filter(
            crop_farming__production_data__in=production_data
        ).aggregate(total_revenue=Sum("revenue_rands"), total_kg=Sum("quantity_kg"))

        total_hectares += crop_farming["total_hectares"] or 0
        total_revenue += crop_sales["total_revenue"] or 0
        total_production_kg += crop_sales["total_kg"] or 0

        # Firewood
        firewood_production = models.FirewoodProduction.objects.filter(
            production_data__in=production_data
        ).aggregate(total_kg=Sum("produced_kg"))

        firewood_sales = models.FirewoodSales.objects.filter(
            production_data__in=production_data
        ).aggregate(total_revenue=Sum("revenue"))

        total_production_kg += firewood_production["total_kg"] or 0
        total_revenue += firewood_sales["total_revenue"] or 0

        # Land restoration
        land_restoration = models.LandRestoration.objects.filter(
            production_data__in=production_data
        ).aggregate(total_hectares=Sum("hectares_restored"))

        total_hectares += land_restoration["total_hectares"] or 0

        # Bush clearing
        bush_clearing = models.BushClearing.objects.filter(
            production_data__in=production_data
        ).aggregate(total_hectares=Sum("hectares"))

        total_hectares += bush_clearing["total_hectares"] or 0

        # Activity distribution (already filtered through production_data)
        activity_counts = {}
        for prod in production_data:
            for activity in prod.activities:
                activity_counts[activity] = activity_counts.get(activity, 0) + 1

        # Production trends (7 days)
        if start_date_str and end_date_str:
            trend_end_date = end_date
        else:
            trend_end_date = datetime.now().date()

        trend_dates = []
        charcoal_trend = []
        firewood_trend = []
        crops_trend = []

        for i in range(7):
            date = trend_end_date - timedelta(days=6 - i)
            trend_dates.append(date.strftime("%Y-%m-%d"))

            # Build daily filter
            daily_filter = Q(activity_date=date)
            if not is_hq:
                daily_filter &= Q(business=user_business)

            daily_production = ProductionData.objects.filter(daily_filter)

            daily_charcoal = (
                models.CharcoalProduction.objects.filter(
                    production_data__in=daily_production
                ).aggregate(Sum("produced_kg"))["produced_kg__sum"] or 0
            )
            charcoal_trend.append(float(daily_charcoal))

            daily_firewood = (
                models.FirewoodProduction.objects.filter(
                    production_data__in=daily_production
                ).aggregate(Sum("produced_kg"))["produced_kg__sum"] or 0
            )
            firewood_trend.append(float(daily_firewood))

            daily_crops = (
                CropSale.objects.filter(
                    crop_farming__production_data__in=daily_production
                ).aggregate(Sum("quantity_kg"))["quantity_kg__sum"] or 0
            )
            crops_trend.append(float(daily_crops))

        # Revenue by province
        if is_hq:
            # HQ sees all provinces
            province_revenues = {}
            businesses = Business.objects.all()
            for business in businesses:
                province = business.get_province_display()
                if province not in province_revenues:
                    province_revenues[province] = 0

                business_production = production_data.filter(business=business)

                business_charcoal_revenue = (
                    models.CharcoalSales.objects.filter(
                        production_data__in=business_production
                    ).aggregate(Sum("revenue"))["revenue__sum"] or 0
                )

                business_crop_revenue = (
                    CropSale.objects.filter(
                        crop_farming__production_data__in=business_production
                    ).aggregate(Sum("revenue_rands"))["revenue_rands__sum"] or 0
                )

                business_firewood_revenue = (
                    models.FirewoodSales.objects.filter(
                        production_data__in=business_production
                    ).aggregate(Sum("revenue"))["revenue__sum"] or 0
                )

                province_revenues[province] += (
                    business_charcoal_revenue
                    + business_crop_revenue
                    + business_firewood_revenue
                )
        else:
            # Business users only see their own province
            province_revenues = {
                user_business.get_province_display(): float(total_revenue)
            }

        # Business performance
        business_performance = []
        if is_hq:
            for business in Business.objects.all():
                business_production = production_data.filter(business=business)

                business_charcoal = (
                    models.CharcoalSales.objects.filter(
                        production_data__in=business_production
                    ).aggregate(Sum("revenue"))["revenue__sum"] or 0
                )

                business_crops = (
                    CropSale.objects.filter(
                        crop_farming__production_data__in=business_production
                    ).aggregate(Sum("revenue_rands"))["revenue_rands__sum"] or 0
                )

                business_firewood = (
                    models.FirewoodSales.objects.filter(
                        production_data__in=business_production
                    ).aggregate(Sum("revenue"))["revenue__sum"] or 0
                )

                business_revenue = business_charcoal + business_crops + business_firewood

                if business_revenue > 0:
                    business_performance.append({
                        "business": business.name, 
                        "revenue": float(business_revenue)
                    })
        else:
            # Business users see only their own performance
            business_performance = [{
                "business": user_business.name,
                "revenue": float(total_revenue)
            }]

        # Active businesses count
        if is_hq:
            active_businesses = production_data.values("business").distinct().count()
        else:
            # For business users, it's always 1 (themselves)
            active_businesses = 1 if production_data.exists() else 0

        # Prepare response data
        data = {
            "kpis": {
                "total_production_kg": f"{total_production_kg:,.0f}",
                "total_revenue": f"{total_revenue:,.2f}",
                "total_hectares": f"{total_hectares:,.1f}",
                "active_businesses": active_businesses,
            },
            "production_trends": {
                "dates": trend_dates,
                "charcoal": charcoal_trend,
                "firewood": firewood_trend,
                "crops": crops_trend,
            },
            "activity_distribution": {
                "labels": list(activity_counts.keys()),
                "counts": list(activity_counts.values()),
            },
            "revenue_by_province": {
                "provinces": list(province_revenues.keys()),
                "revenues": [float(v) for v in province_revenues.values()],
            },
            "business_performance": {
                "businesses": [bp["business"] for bp in business_performance],
                "revenues": [bp["revenue"] for bp in business_performance],
            },
        }

        return JsonResponse(data)

    except Exception as e:
        import traceback
        logger.error(f"Analytics API Overview Error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)


@login_required
def analytics_api_crop_farming(request):
    """API endpoint for crop farming analytics"""
    try:
        user = request.user
        is_hq = user.is_staff or user.is_superuser
        
        # Simplified business detection
        if not is_hq:
            user_business = user
        else:
            user_business = None

        start_date_str = request.GET.get("start_date")
        end_date_str = request.GET.get("end_date")

        crop_farming_filter = Q()

        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                crop_farming_filter &= Q(date__range=[start_date, end_date])
            except ValueError:
                return JsonResponse(
                    {"error": "Invalid date format. Use YYYY-MM-DD"}, status=400
                )

        if not is_hq:
            crop_farming_filter &= Q(production_data__business=user_business)

        crop_farming = CropFarming.objects.filter(crop_farming_filter)

        kpis = {
            "total_hectares_worked": crop_farming.aggregate(
                Sum("area_worked_hectares")
            )["area_worked_hectares__sum"]
            or 0,
            "unique_crops_grown": crop_farming.values("which_crop").distinct().count(),
            "farms_with_pest_issues": crop_farming.filter(
                pests_identified__isnull=False
            ).count(),
            "farms_with_disease_issues": crop_farming.filter(
                diseases_observed=True
            ).count(),
        }

        total_harvested_kg = 0
        total_sold_kg = 0
        total_revenue = 0

        for cf in crop_farming:
            total_harvested_kg += cf.total_harvested_kg
            total_sold_kg += cf.total_sold_kg
            total_revenue += cf.total_revenue

        kpis["total_harvested_kg"] = f"{total_harvested_kg:,.0f}"
        kpis["total_sold_kg"] = f"{total_sold_kg:,.0f}"
        kpis["total_revenue"] = f"{total_revenue:,.2f}"

        if kpis["total_hectares_worked"] > 0:
            yield_per_hectare = total_harvested_kg / kpis["total_hectares_worked"]
            kpis["avg_yield_kg_per_hectare"] = f"{yield_per_hectare:.1f}"
        else:
            kpis["avg_yield_kg_per_hectare"] = "0.0"

        crop_data = {}
        for cf in crop_farming.prefetch_related("harvests", "sales", "which_crop"):
            for crop in cf.which_crop.all():
                crop_name = crop.crop_type
                if crop_name not in crop_data:
                    crop_data[crop_name] = {"harvested": 0, "sold": 0}

                harvest = cf.harvests.filter(crop=crop).first()
                if harvest:
                    crop_data[crop_name]["harvested"] += float(harvest.quantity_kg)

                for sale in cf.sales.filter(crop=crop):
                    crop_data[crop_name]["sold"] += float(sale.quantity_kg)

        input_usage = {}
        for cf in crop_farming.prefetch_related("inputs_applied"):
            for input_item in cf.inputs_applied.all():
                input_name = input_item.name
                input_usage[input_name] = input_usage.get(input_name, 0) + 1

        pest_disease_data = (
            crop_farming.annotate(month=TruncMonth("date"))
            .values("month")
            .annotate(
                pest_count=Count("pests_identified"),
                disease_count=Count(
                    "diseases_identified", filter=Q(diseases_observed=True)
                ),
            )
            .order_by("month")
        )

        yield_trends = []
        yield_dates = []

        for cf in crop_farming.order_by("date"):
            if cf.area_worked_hectares > 0:
                daily_yield = cf.total_harvested_kg / cf.area_worked_hectares
                yield_trends.append(float(daily_yield))
                yield_dates.append(cf.date.strftime("%Y-%m-%d"))

        data = {
            "kpis": kpis,
            "harvest_vs_sales": {
                "crop_types": list(crop_data.keys()),
                "harvested": [
                    crop_data[crop]["harvested"] for crop in crop_data.keys()
                ],
                "sold": [crop_data[crop]["sold"] for crop in crop_data.keys()],
            },
            "input_usage": {
                "input_types": list(input_usage.keys()),
                "usage_counts": list(input_usage.values()),
            },
            "pest_disease_incidents": {
                "months": [pd["month"].strftime("%b %Y") for pd in pest_disease_data],
                "pest_counts": [pd["pest_count"] for pd in pest_disease_data],
                "disease_counts": [pd["disease_count"] for pd in pest_disease_data],
            },
            "yield_trends": {"dates": yield_dates, "yield_per_hectare": yield_trends},
        }

        return JsonResponse(data)
    except Exception as e:
        import traceback
        logger.error(f"Analytics API Crop Farming Error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)


@login_required
def analytics_api_charcoal(request):
    """API endpoint for charcoal analytics"""
    try:
        user = request.user
        is_hq = user.is_staff or user.is_superuser
        
        # Simplified business detection
        if not is_hq:
            user_business = user
        else:
            user_business = None

        start_date_str = request.GET.get("start_date")
        end_date_str = request.GET.get("end_date")

        production_filter = Q()

        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                production_filter &= Q(
                    production_data__activity_date__range=[start_date, end_date]
                )
            except ValueError:
                return JsonResponse(
                    {"error": "Invalid date format. Use YYYY-MM-DD"}, status=400
                )

        if not is_hq:
            production_filter &= Q(production_data__business=user_business)

        charcoal_production = models.CharcoalProduction.objects.filter(
            production_filter
        )
        charcoal_sales = models.CharcoalSales.objects.filter(production_filter)

        kpis = {
            "total_produced_kg": charcoal_production.aggregate(Sum("produced_kg"))[
                "produced_kg__sum"
            ]
            or 0,
            "total_sold_kg": charcoal_sales.aggregate(Sum("quantity_kg"))[
                "quantity_kg__sum"
            ]
            or 0,
            "total_revenue": charcoal_sales.aggregate(Sum("revenue"))["revenue__sum"]
            or 0,
            "total_kilns_burned": charcoal_production.aggregate(Sum("kilns_burned"))[
                "kilns_burned__sum"
            ]
            or 0,
            "avg_stock_kg": charcoal_production.aggregate(Avg("stock_kg"))[
                "stock_kg__avg"
            ]
            or 0,
        }

        for key, value in kpis.items():
            if "total" in key or "avg" in key:
                kpis[key] = f"{float(value):,.0f}"

        daily_production = {}
        for prod in charcoal_production.select_related("production_data"):
            date = prod.production_data.activity_date.strftime("%Y-%m-%d")
            daily_production[date] = daily_production.get(date, 0) + float(
                prod.produced_kg or 0
            )

        prod_vs_sales = {}
        for prod in charcoal_production.select_related("production_data"):
            date = prod.production_data.activity_date.strftime("%Y-%m-%d")
            prod_vs_sales[date] = prod_vs_sales.get(date, {"production": 0, "sales": 0})
            prod_vs_sales[date]["production"] += float(prod.produced_kg or 0)

        for sale in charcoal_sales.select_related("production_data"):
            date = sale.production_data.activity_date.strftime("%Y-%m-%d")
            if date not in prod_vs_sales:
                prod_vs_sales[date] = {"production": 0, "sales": 0}
            prod_vs_sales[date]["sales"] += float(sale.quantity_kg or 0)

        kiln_efficiency = {}
        for prod in charcoal_production:
            if prod.kilns_burned > 0 and prod.produced_kg:
                efficiency = float(prod.produced_kg) / prod.kilns_burned
                kiln_num = f"Kiln {prod.id % 10 + 1}"
                kiln_efficiency[kiln_num] = kiln_efficiency.get(kiln_num, [])
                kiln_efficiency[kiln_num].append(efficiency)

        kiln_avg_efficiency = {}
        for kiln, efficiencies in kiln_efficiency.items():
            kiln_avg_efficiency[kiln] = sum(efficiencies) / len(efficiencies)

        data = {
            "kpis": kpis,
            "daily_production": {
                "dates": sorted(daily_production.keys()),
                "daily_production": [
                    daily_production[date] for date in sorted(daily_production.keys())
                ],
            },
            "production_vs_sales": {
                "dates": sorted(prod_vs_sales.keys()),
                "production": [
                    prod_vs_sales[date]["production"]
                    for date in sorted(prod_vs_sales.keys())
                ],
                "sales": [
                    prod_vs_sales[date]["sales"]
                    for date in sorted(prod_vs_sales.keys())
                ],
            },
            "kiln_efficiency": {
                "kiln_numbers": list(kiln_avg_efficiency.keys()),
                "efficiency_rates": [
                    round(eff, 1) for eff in kiln_avg_efficiency.values()
                ],
            },
        }

        return JsonResponse(data)

    except Exception as e:
        import traceback
        logger.error(f"Analytics API Charcoal Error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)


@login_required
def analytics_api_firewood(request):
    """API endpoint for firewood analytics"""
    try:
        user = request.user
        is_hq = user.is_staff or user.is_superuser
        
        # Simplified business detection
        if not is_hq:
            user_business = user
        else:
            user_business = None

        start_date_str = request.GET.get("start_date")
        end_date_str = request.GET.get("end_date")

        production_filter = Q()

        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                production_filter &= Q(
                    production_data__activity_date__range=[start_date, end_date]
                )
            except ValueError:
                return JsonResponse(
                    {"error": "Invalid date format. Use YYYY-MM-DD"}, status=400
                )

        if not is_hq:
            production_filter &= Q(production_data__business=user_business)

        firewood_production = models.FirewoodProduction.objects.filter(
            production_filter
        )
        firewood_sales = models.FirewoodSales.objects.filter(production_filter)

        kpis = {
            "total_produced_kg": firewood_production.aggregate(Sum("produced_kg"))[
                "produced_kg__sum"
            ]
            or 0,
            "total_sold_kg": firewood_sales.aggregate(Sum("quantity_kg"))[
                "quantity_kg__sum"
            ]
            or 0,
            "total_revenue": firewood_sales.aggregate(Sum("revenue"))["revenue__sum"]
            or 0,
            "avg_stock_kg": firewood_production.aggregate(Avg("stock_kg"))[
                "stock_kg__avg"
            ]
            or 0,
        }

        for key, value in kpis.items():
            kpis[key] = f"{float(value):,.0f}"

        production_trend = {}
        sales_trend = {}

        for prod in firewood_production.select_related("production_data"):
            date = prod.production_data.activity_date.strftime("%Y-%m-%d")
            production_trend[date] = production_trend.get(date, 0) + float(
                prod.produced_kg or 0
            )

        for sale in firewood_sales.select_related("production_data"):
            date = sale.production_data.activity_date.strftime("%Y-%m-%d")
            sales_trend[date] = sales_trend.get(date, 0) + float(sale.quantity_kg or 0)

        all_dates = sorted(
            set(list(production_trend.keys()) + list(sales_trend.keys()))
        )

        data = {
            "kpis": kpis,
            "production_sales_trend": {
                "dates": all_dates,
                "production": [production_trend.get(date, 0) for date in all_dates],
                "sales": [sales_trend.get(date, 0) for date in all_dates],
            },
        }

        return JsonResponse(data)

    except Exception as e:
        import traceback
        logger.error(f"Analytics API Firewood Error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)


@login_required
def analytics_api_land_restoration(request):
    """API endpoint for land restoration analytics"""
    try:
        user = request.user
        is_hq = user.is_staff or user.is_superuser
        
        # Simplified business detection
        if not is_hq:
            user_business = user
        else:
            user_business = None

        start_date_str = request.GET.get("start_date")
        end_date_str = request.GET.get("end_date")

        restoration_filter = Q()

        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                restoration_filter &= Q(
                    production_data__activity_date__range=[start_date, end_date]
                )
            except ValueError:
                return JsonResponse(
                    {"error": "Invalid date format. Use YYYY-MM-DD"}, status=400
                )

        if not is_hq:
            restoration_filter &= Q(production_data__business=user_business)

        land_restoration = models.LandRestoration.objects.filter(restoration_filter)

        kpis = {
            "total_hectares_restored": land_restoration.aggregate(
                Sum("hectares_restored")
            )["hectares_restored__sum"]
            or 0,
            "erosion_controls_implemented": land_restoration.filter(
                erosion_control_implemented=True
            ).count(),
            "wildlife_sightings_count": land_restoration.exclude(
                wildlife_sightings__isnull=True
            )
            .exclude(wildlife_sightings="")
            .count(),
            "soil_improvement_percentage": 85,
        }

        kpis["total_hectares_restored"] = (
            f"{float(kpis['total_hectares_restored']):,.1f}"
        )

        monthly_progress = (
            land_restoration.annotate(month=TruncMonth("production_data__activity_date"))
            .values("month")
            .annotate(total_hectares=Sum("hectares_restored"))
            .order_by("month")
        )

        erosion_methods = {}
        for restoration in land_restoration:
            if (
                restoration.erosion_control_implemented
                and restoration.erosion_control_methods
            ):
                methods = restoration.erosion_control_methods.split(",")
                for method in methods:
                    method = method.strip()
                    erosion_methods[method] = erosion_methods.get(method, 0) + 1

        data = {
            "kpis": kpis,
            "monthly_progress": {
                "months": [mp["month"].strftime("%b %Y") for mp in monthly_progress],
                "hectares_restored": [
                    float(mp["total_hectares"] or 0) for mp in monthly_progress
                ],
            },
            "erosion_methods": {
                "methods": list(erosion_methods.keys()),
                "counts": list(erosion_methods.values()),
            },
        }

        return JsonResponse(data)

    except Exception as e:
        import traceback
        logger.error(f"Analytics API Land Restoration Error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)


@login_required
def analytics_api_livestock(request):
    """API endpoint for livestock feed analytics"""
    try:
        user = request.user
        is_hq = user.is_staff or user.is_superuser
        
        # Simplified business detection
        if not is_hq:
            user_business = user
        else:
            user_business = None

        start_date_str = request.GET.get("start_date")
        end_date_str = request.GET.get("end_date")

        production_filter = Q()

        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                production_filter &= Q(
                    production_data__activity_date__range=[start_date, end_date]
                )
            except ValueError:
                return JsonResponse(
                    {"error": "Invalid date format. Use YYYY-MM-DD"}, status=400
                )

        if not is_hq:
            production_filter &= Q(production_data__business=user_business)

        livestock_production = models.AnimalFeedProduction.objects.filter(
            production_filter
        )
        livestock_sales = models.AnimalFeedSales.objects.filter(production_filter)

        kpis = {
            "total_produced_kg": livestock_production.aggregate(Sum("produced_kg"))[
                "produced_kg__sum"
            ]
            or 0,
            "total_sold_kg": livestock_sales.aggregate(Sum("quantity_kg"))[
                "quantity_kg__sum"
            ]
            or 0,
            "total_revenue": livestock_sales.aggregate(Sum("revenue"))["revenue__sum"]
            or 0,
            "avg_stock_kg": livestock_production.aggregate(Avg("stock_kg"))[
                "stock_kg__avg"
            ]
            or 0,
        }

        for key, value in kpis.items():
            kpis[key] = f"{float(value):,.0f}"

        production_data_dict = {}
        stock_data = {}

        for prod in livestock_production.select_related("production_data"):
            date = prod.production_data.activity_date.strftime("%Y-%m-%d")
            production_data_dict[date] = production_data_dict.get(date, 0) + float(
                prod.produced_kg or 0
            )
            stock_data[date] = float(prod.stock_kg or 0)

        all_dates = sorted(production_data_dict.keys())

        data = {
            "kpis": kpis,
            "production_stock_levels": {
                "dates": all_dates,
                "production": [production_data_dict.get(date, 0) for date in all_dates],
                "stock_levels": [stock_data.get(date, 0) for date in all_dates],
            },
        }

        return JsonResponse(data)

    except Exception as e:
        import traceback
        logger.error(f"Analytics API Livestock Error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)


@login_required
def analytics_api_bush_clearing(request):
    """API endpoint for bush clearing analytics"""
    try:
        user = request.user
        is_hq = user.is_staff or user.is_superuser
        
        # Simplified business detection
        if not is_hq:
            user_business = user
        else:
            user_business = None

        start_date_str = request.GET.get("start_date")
        end_date_str = request.GET.get("end_date")

        clearing_filter = Q()

        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                clearing_filter &= Q(
                    production_data__activity_date__range=[start_date, end_date]
                )
            except ValueError:
                return JsonResponse(
                    {"error": "Invalid date format. Use YYYY-MM-DD"}, status=400
                )

        if not is_hq:
            clearing_filter &= Q(production_data__business=user_business)

        bush_clearing = models.BushClearing.objects.filter(clearing_filter)

        kpis = {
            "total_hectares_cleared": bush_clearing.aggregate(Sum("hectares"))[
                "hectares__sum"
            ]
            or 0
        }

        kpis["total_hectares_cleared"] = f"{float(kpis['total_hectares_cleared']):,.1f}"

        monthly_progress = (
            bush_clearing.annotate(month=TruncMonth("production_data__activity_date"))
            .values("month")
            .annotate(total_hectares=Sum("hectares"))
            .order_by("month")
        )

        method_distribution = {"Manual": 0, "Machine": 0}
        for clearing in bush_clearing:
            method = getattr(clearing, 'clearing_method', None) or "Manual"
            method_distribution[method] = method_distribution.get(method, 0) + 1

        data = {
            "kpis": kpis,
            "monthly_progress": {
                "months": [mp["month"].strftime("%b %Y") for mp in monthly_progress],
                "hectares_cleared": [
                    float(mp["total_hectares"] or 0) for mp in monthly_progress
                ],
            },
            "clearing_methods": {
                "methods": list(method_distribution.keys()),
                "counts": list(method_distribution.values()),
            },
        }

        return JsonResponse(data)

    except Exception as e:
        import traceback
        logger.error(f"Analytics API Bush Clearing Error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)


@login_required
def analytics_api_briquette(request):
    """API endpoint for briquette analytics"""
    try:
        user = request.user
        is_hq = user.is_staff or user.is_superuser
        
        # Simplified business detection
        if not is_hq:
            user_business = user
        else:
            user_business = None

        start_date_str = request.GET.get("start_date")
        end_date_str = request.GET.get("end_date")

        production_filter = Q()

        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                production_filter &= Q(
                    production_data__activity_date__range=[start_date, end_date]
                )
            except ValueError:
                return JsonResponse(
                    {"error": "Invalid date format. Use YYYY-MM-DD"}, status=400
                )

        if not is_hq:
            production_filter &= Q(production_data__business=user_business)

        briquette_production = models.BriquetteProduction.objects.filter(
            production_filter
        )
        briquette_sales = models.BriquetteSales.objects.filter(production_filter)

        kpis = {
            "total_produced_kg": briquette_production.aggregate(Sum("produced_kg"))[
                "produced_kg__sum"
            ]
            or 0,
            "avg_banana_poles_kg": briquette_production.aggregate(Avg("banana_poles_kg"))[
                "banana_poles_kg__avg"
            ]
            or 0,
            "total_sold_kg": briquette_sales.aggregate(Sum("quantity_kg"))[
                "quantity_kg__sum"
            ]
            or 0,
            "total_revenue": briquette_sales.aggregate(Sum("revenue"))["revenue__sum"]
            or 0,
        }

        for key, value in kpis.items():
            kpis[key] = f"{float(value):,.0f}"

        production_trend = {}

        for prod in briquette_production.select_related("production_data"):
            date = prod.production_data.activity_date.strftime("%Y-%m-%d")
            production_trend[date] = production_trend.get(date, 0) + float(
                prod.produced_kg or 0
            )

        all_dates = sorted(production_trend.keys())

        data = {
            "kpis": kpis,
            "production_trend": {
                "dates": all_dates,
                "production": [production_trend.get(date, 0) for date in all_dates],
            },
        }

        return JsonResponse(data)

    except Exception as e:
        import traceback
        logger.error(f"Analytics API Briquette Error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)


@login_required
def analytics_api_biochar(request):
    """API endpoint for biochar analytics"""
    try:
        user = request.user
        is_hq = user.is_staff or user.is_superuser
        
        # Simplified business detection
        if not is_hq:
            user_business = user
        else:
            user_business = None

        start_date_str = request.GET.get("start_date")
        end_date_str = request.GET.get("end_date")

        production_filter = Q()

        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                production_filter &= Q(
                    production_data__activity_date__range=[start_date, end_date]
                )
            except ValueError:
                return JsonResponse(
                    {"error": "Invalid date format. Use YYYY-MM-DD"}, status=400
                )

        if not is_hq:
            production_filter &= Q(production_data__business=user_business)

        biochar_data = models.BiocharProduction.objects.filter(production_filter)
        biochar_sales = models.BiocharSales.objects.filter(production_filter)

        kpis = {
            "total_produced_kg": biochar_data.aggregate(Sum("produced_kg"))[
                "produced_kg__sum"
            ]
            or 0,
            "avg_quantity": biochar_sales.aggregate(Avg("quantity_kg"))[
                "quantity_kg__avg"
            ]
            or 0,
            "total_sold": biochar_sales.aggregate(Sum("quantity_kg"))[
                "quantity_kg__sum"
            ]
            or 0,
            "total_revenue": biochar_sales.aggregate(Sum("revenue"))["revenue__sum"]
            or 0,
        }

        for key, value in kpis.items():
            kpis[key] = f"{float(value):,.0f}"

        production_trend = {}

        for prod in biochar_data.select_related("production_data"):
            date = prod.production_data.activity_date.strftime("%Y-%m-%d")
            production_trend[date] = production_trend.get(date, 0) + float(
                prod.produced_kg or 0
            )

        all_dates = sorted(production_trend.keys())

        data = {
            "kpis": kpis,
            "production_trend": {
                "dates": all_dates,
                "production": [production_trend.get(date, 0) for date in all_dates],
            },
        }

        return JsonResponse(data)

    except Exception as e:
        import traceback
        logger.error(f"Analytics API Biochar Error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)


@login_required
def analytics_api_herbicide(request):
    """API endpoint for herbicide analytics"""
    try:
        user = request.user
        is_hq = user.is_staff or user.is_superuser
        
        # Simplified business detection
        if not is_hq:
            user_business = user
        else:
            user_business = None

        start_date_str = request.GET.get("start_date")
        end_date_str = request.GET.get("end_date")

        production_filter = Q()

        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                production_filter &= Q(
                    production_data__activity_date__range=[start_date, end_date]
                )
            except ValueError:
                return JsonResponse(
                    {"error": "Invalid date format. Use YYYY-MM-DD"}, status=400
                )

        if not is_hq:
            production_filter &= Q(production_data__business=user_business)

        herbicide_data = (
            models.HerbicideApplication.objects.filter(production_filter)
            .select_related("production_data", "production_data__business")
            .order_by("production_data__activity_date")
        )

        total_applications = herbicide_data.count()
        total_area_covered = 0
        herbicide_usage_by_type = defaultdict(float)
        herbicide_application_count_by_type = defaultdict(int)
        invasive_species_targeted = Counter()
        daily_applications = defaultdict(int)
        daily_area_coverage = defaultdict(float)
        business_applications = defaultdict(int)
        issues_count = 0
        applications_with_issues = []
        total_herbicide_volume = 0

        herbicide_type_dict = dict(models.HerbicideApplication.HERBICIDE_TYPE_CHOICES)
        species_dict = dict(models.HerbicideApplication.INVASIVE_SPECIES_CHOICES)

        for application in herbicide_data:
            if application.total_area_covered:
                total_area_covered += float(application.total_area_covered)
                daily_area_coverage[str(application.production_data.activity_date)] += (
                    float(application.total_area_covered)
                )

            daily_applications[str(application.production_data.activity_date)] += 1

            business_name = (
                application.production_data.business.name
                if application.production_data.business
                else "Unknown"
            )
            business_applications[business_name] += 1

            if application.herbicide_types:
                for herbicide_type in application.herbicide_types:
                    herbicide_application_count_by_type[herbicide_type] += 1

                    if (
                        application.herbicide_amounts
                        and herbicide_type in application.herbicide_amounts
                    ):
                        amount = application.herbicide_amounts.get(herbicide_type, 0)
                        try:
                            amount_float = float(amount) if amount else 0
                            herbicide_usage_by_type[herbicide_type] += amount_float
                            total_herbicide_volume += amount_float
                        except (ValueError, TypeError):
                            pass

            if application.invasive_species_targeted:
                for species in application.invasive_species_targeted:
                    invasive_species_targeted[species] += 1

            if application.issues_experienced:
                issues_count += 1
                applications_with_issues.append(
                    {
                        "date": str(application.production_data.activity_date),
                        "business": business_name,
                        "details": application.issue_details or "No details provided",
                    }
                )

        avg_area_per_application = (
            total_area_covered / total_applications if total_applications > 0 else 0
        )
        avg_herbicide_per_hectare = (
            total_herbicide_volume / total_area_covered if total_area_covered > 0 else 0
        )
        issue_rate = (
            (issues_count / total_applications * 100) if total_applications > 0 else 0
        )

        herbicide_usage_formatted = []
        for herbicide_type, total_amount in herbicide_usage_by_type.items():
            herbicide_usage_formatted.append(
                {
                    "type": herbicide_type,
                    "display_name": herbicide_type_dict.get(
                        herbicide_type, herbicide_type.replace("_", " ").title()
                    ),
                    "total_amount_litres": round(total_amount, 2),
                    "application_count": herbicide_application_count_by_type[
                        herbicide_type
                    ],
                    "avg_amount_per_application": round(
                        total_amount
                        / herbicide_application_count_by_type[herbicide_type],
                        2,
                    )
                    if herbicide_application_count_by_type[herbicide_type] > 0
                    else 0,
                }
            )

        invasive_species_formatted = []
        for species, count in invasive_species_targeted.items():
            invasive_species_formatted.append(
                {
                    "species": species,
                    "display_name": species_dict.get(
                        species, species.replace("_", " ").title()
                    ),
                    "target_count": count,
                    "percentage": round((count / total_applications * 100), 2)
                    if total_applications > 0
                    else 0,
                }
            )

        herbicide_usage_formatted.sort(
            key=lambda x: x["total_amount_litres"], reverse=True
        )
        invasive_species_formatted.sort(key=lambda x: x["target_count"], reverse=True)

        daily_data = []
        for date_str in sorted(daily_applications.keys()):
            daily_data.append(
                {
                    "date": date_str,
                    "applications": daily_applications[date_str],
                    "area_covered": round(daily_area_coverage[date_str], 2),
                }
            )

        business_data = [
            {"business": business, "applications": count}
            for business, count in sorted(
                business_applications.items(), key=lambda x: x[1], reverse=True
            )
        ]

        response_data = {
            "summary": {
                "total_applications": total_applications,
                "total_area_covered_hectares": round(total_area_covered, 2),
                "total_herbicide_volume_litres": round(total_herbicide_volume, 2),
                "avg_area_per_application": round(avg_area_per_application, 2),
                "avg_herbicide_per_hectare": round(avg_herbicide_per_hectare, 2),
                "applications_with_issues": issues_count,
                "issue_rate_percentage": round(issue_rate, 2),
            },
            "herbicide_usage": herbicide_usage_formatted,
            "invasive_species_targeted": invasive_species_formatted,
            "daily_trends": daily_data,
            "business_breakdown": business_data,
            "issues": {
                "total_issues": issues_count,
                "issue_details": applications_with_issues,
            },
            "date_range": {
                "start_date": start_date_str or "All time",
                "end_date": end_date_str or "All time",
            },
        }

        return JsonResponse(response_data)

    except Exception as e:
        import traceback
        logger.error(f"Analytics API Herbicide Error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)


@login_required
def analytics_api_herbicide_detailed(request):
    """Extended herbicide analysis"""
    try:
        user = request.user
        is_hq = user.is_staff or user.is_superuser
        
        # Simplified business detection
        if not is_hq:
            user_business = user
        else:
            user_business = None

        start_date_str = request.GET.get("start_date")
        end_date_str = request.GET.get("end_date")

        production_filter = Q()

        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                production_filter &= Q(
                    production_data__activity_date__range=[start_date, end_date]
                )
            except ValueError:
                return JsonResponse(
                    {"error": "Invalid date format. Use YYYY-MM-DD"}, status=400
                )

        if not is_hq:
            production_filter &= Q(production_data__business=user_business)

        herbicide_data = models.HerbicideApplication.objects.filter(
            production_filter
        ).select_related("production_data", "production_data__business")

        herbicide_combinations = Counter()
        species_herbicide_effectiveness = defaultdict(lambda: defaultdict(list))
        monthly_trends = defaultdict(
            lambda: {"applications": 0, "area": 0, "volume": 0, "issues": 0}
        )

        for application in herbicide_data:
            if application.herbicide_types and len(application.herbicide_types) > 1:
                combo = tuple(sorted(application.herbicide_types))
                herbicide_combinations[combo] += 1

            if application.invasive_species_targeted and application.herbicide_types:
                for species in application.invasive_species_targeted:
                    for herbicide in application.herbicide_types:
                        effectiveness_score = (
                            1 if not application.issues_experienced else 0
                        )
                        species_herbicide_effectiveness[species][herbicide].append(
                            effectiveness_score
                        )

            month_key = application.production_data.activity_date.strftime("%Y-%m")
            monthly_trends[month_key]["applications"] += 1
            if application.total_area_covered:
                monthly_trends[month_key]["area"] += float(
                    application.total_area_covered
                )
            if application.herbicide_amounts:
                total_volume = sum(
                    float(amt) for amt in application.herbicide_amounts.values() if amt
                )
                monthly_trends[month_key]["volume"] += total_volume
            if application.issues_experienced:
                monthly_trends[month_key]["issues"] += 1

        effectiveness_analysis = {}
        herbicide_type_dict = dict(models.HerbicideApplication.HERBICIDE_TYPE_CHOICES)
        species_dict = dict(models.HerbicideApplication.INVASIVE_SPECIES_CHOICES)

        for species, herbicides in species_herbicide_effectiveness.items():
            effectiveness_analysis[species] = {}
            for herbicide, scores in herbicides.items():
                avg_effectiveness = sum(scores) / len(scores) * 100 if scores else 0
                effectiveness_analysis[species][herbicide] = {
                    "effectiveness_percentage": round(avg_effectiveness, 2),
                    "sample_size": len(scores),
                    "herbicide_display": herbicide_type_dict.get(herbicide, herbicide),
                    "species_display": species_dict.get(species, species),
                }

        popular_combinations = [
            {
                "combination": [herbicide_type_dict.get(h, h) for h in combo],
                "usage_count": count,
            }
            for combo, count in herbicide_combinations.most_common(10)
        ]

        monthly_data = [
            {
                "month": month,
                "applications": data["applications"],
                "area_hectares": round(data["area"], 2),
                "volume_litres": round(data["volume"], 2),
                "issues": data["issues"],
                "issue_rate": round((data["issues"] / data["applications"] * 100), 2)
                if data["applications"] > 0
                else 0,
            }
            for month, data in sorted(monthly_trends.items())
        ]

        detailed_response = {
            "herbicide_combinations": popular_combinations,
            "effectiveness_analysis": effectiveness_analysis,
            "monthly_trends": monthly_data,
            "date_range": {
                "start_date": start_date_str or "All time",
                "end_date": end_date_str or "All time",
            },
        }

        return JsonResponse(detailed_response)

    except Exception as e:
        import traceback
        logger.error(f"Analytics API Herbicide Detailed Error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)


@login_required
def analytics_export(request):
    """Export analytics data as CSV"""
    try:
        user = request.user
        is_hq = user.is_staff or user.is_superuser
        
        # Simplified business detection
        if not is_hq:
            user_business = user
        else:
            user_business = None

        start_date = datetime.strptime(request.GET.get("start_date"), "%Y-%m-%d").date()
        end_date = datetime.strptime(request.GET.get("end_date"), "%Y-%m-%d").date()
        section = request.GET.get("section", "overview")

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = (
            f'attachment; filename="analytics_{section}_{start_date}_to_{end_date}.csv"'
        )

        writer = csv.writer(response)

        production_filter = Q(activity_date__range=[start_date, end_date])
        if not is_hq:
            production_filter &= Q(business=user_business)

        if section == "overview":
            writer.writerow(["Date", "Business", "Province", "Activities", "Total Revenue"])

            production_data = ProductionData.objects.filter(
                production_filter
            ).select_related("business")

            for prod in production_data:
                total_revenue = 0

                if hasattr(prod, "charcoal_sales"):
                    total_revenue += float(prod.charcoal_sales.revenue or 0)

                if hasattr(prod, "crop_farming"):
                    total_revenue += prod.crop_farming.total_revenue

                if hasattr(prod, "firewood_sales"):
                    total_revenue += float(prod.firewood_sales.revenue or 0)

                writer.writerow(
                    [
                        prod.activity_date,
                        prod.business.name,
                        prod.business.get_province_display(),
                        ", ".join(prod.activities),
                        total_revenue,
                    ]
                )

        elif section == "crop-farming":
            writer.writerow(
                [
                    "Date",
                    "Business",
                    "Crops",
                    "Hectares Worked",
                    "Harvested (kg)",
                    "Sold (kg)",
                    "Revenue (R)",
                ]
            )

            crop_farming = (
                CropFarming.objects.filter(
                    production_data__activity_date__range=[start_date, end_date]
                )
                .select_related("production_data__business")
                .prefetch_related("which_crop")
            )

            if not is_hq:
                crop_farming = crop_farming.filter(production_data__business=user_business)

            for cf in crop_farming:
                crops = ", ".join([crop.crop_type for crop in cf.which_crop.all()])
                writer.writerow(
                    [
                        cf.date,
                        cf.production_data.business.name,
                        crops,
                        cf.area_worked_hectares,
                        cf.total_harvested_kg,
                        cf.total_sold_kg,
                        cf.total_revenue,
                    ]
                )

        return response
    
    except Exception as e:
        import traceback
        logger.error(f"Analytics Export Error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)