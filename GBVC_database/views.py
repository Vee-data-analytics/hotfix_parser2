from django.views import View
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import login
from django.http import HttpResponseRedirect,HttpResponse,FileResponse , JsonResponse
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.core.exceptions import ValidationError
from django.views import View
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Count, Sum, Avg, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone
from datetime import datetime, timedelta
from django.core.paginator import Paginator
import json
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView
import logging
import traceback
import sys
from .models import ProductionData, Business, ACTIVITY_CHOICES
from .forms import ProductionDataForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import DetailView, DeleteView, TemplateView
from django.urls import reverse_lazy
from django.contrib import messages
from django.shortcuts import get_object_or_404
from django.http import Http404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Q, Sum, Count, Avg, Max
from datetime import datetime
from collections import defaultdict, Counter
import json
import tempfile
import sqlite3
import io
from datetime import datetime
from pathlib import Path
import os

from django.contrib import messages
from django.shortcuts import render, redirect
from django.conf import settings

from django.contrib.admin.views.decorators import staff_member_required
from django.utils.decorators import method_decorator
from django.views.generic import ListView, UpdateView
from django.contrib.auth.decorators import user_passes_test


from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt

from . import models

logger = logging.getLogger(__name__)

from .forms import (
    ProductionDataForm, BriquetteProductionForm, BiocharProductionForm, LivestockProductionForm ,
    AnimalFeedProductionForm, PotatoProductionForm, FirewoodProductionForm,LandRestorationForm,CropFarmingForm, CropHarvestForm, CropSaleForm,HerbicideApplicationForm,

    BushClearingForm, CharcoalProductionForm, SafetyEquipmentForm, PestIdentificationForm, DiseaseIdentificationForm,
    BusinessRegistrationForm
)
from .models import (
    ProductionData, Business, HerbicideApplication, ACTIVITY_CHOICES, Crop, CropFarming, CropHarvest,CropSale, Pest, Disease, Client, Activity, Input,
    ServiceProviderAgreement,LivestockProduction,
    LIVESTOCK_ASSOCIATION_CHOICES,
    COW_TYPE_CHOICES,
    SALES_CHANNEL_CHOICES,
    SALES_METHOD_CHOICES,
    MEETING_FREQUENCY_CHOICES

)
from django.views.generic import UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.contrib import messages
from django.shortcuts import get_object_or_404
from django.views.generic import FormView
from django.contrib.auth import update_session_auth_hash
from django.shortcuts import redirect


from .models import Business
from .forms import BusinessUpdateForm, BusinessPasswordChangeForm

from django.http import JsonResponse
from django.conf import settings

def debug_settings(request):
    return JsonResponse({
        'DEBUG': settings.DEBUG,
        'ALLOWED_HOSTS': settings.ALLOWED_HOSTS,
        'CSRF_TRUSTED_ORIGINS': getattr(settings, 'CSRF_TRUSTED_ORIGINS', 'Not set'),
        'REQUEST_META_HTTP_HOST': request.META.get('HTTP_HOST'),
        'REQUEST_META_HTTP_ORIGIN': request.META.get('HTTP_ORIGIN'),
    })

@login_required
def production_data_success(request):
    """View for successful submission of production data"""
    # Handle new report request
    if request.method == 'POST' and request.POST.get('action') == 'new_report':
        session_keys_to_clear = [
            'production_data_id',
            'completed_steps',
            'impact_story',
            'other_comments',
            'interlude_responses'
        ]
        for key in session_keys_to_clear:
            request.session.pop(key, None)

        request.session.modified = True
        messages.success(request, "Ready to start a new report!")
        return redirect('GBVC_database:production_data_form')

    latest_production = ProductionData.objects.filter(
        business=request.user
    ).order_by('-created_at').first()

    # ALWAYS clear session data after successful submission (if not already cleared)
    if request.session.get('production_data_id'):
        session_keys_to_clear = [
            'production_data_id',
            'completed_steps',
            'impact_story',
            'other_comments',
            'interlude_responses'
        ]
        for key in session_keys_to_clear:
            request.session.pop(key, None)

        request.session.modified = True

    context = {
        'title': 'Submission Successful',
        'production_data': latest_production,
        'can_start_new': True  # Always allow starting new report
    }

    return render(request, 'production/success.html', context)


@staff_member_required
def download_database_backup(request):
    """
    Download a safe backup of the SQLite database.
    Only accessible by staff/admin users.
    """
    try:
        # Get database path
        db_path = settings.DATABASES['default']['NAME']

        # Create a temporary file for the backup
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'gbvc_backup_{timestamp}.sqlite3'

        # Create temp file
        temp_fd, temp_path = tempfile.mkstemp(suffix='.sqlite3')

        try:
            # Use SQLite backup API for safe concurrent backup
            source_conn = sqlite3.connect(db_path)
            backup_conn = sqlite3.connect(temp_path)

            source_conn.backup(backup_conn)

            backup_conn.close()
            source_conn.close()

            # Read the backup file
            with open(temp_path, 'rb') as f:
                backup_data = f.read()

            # Create response
            response = HttpResponse(backup_data, content_type='application/x-sqlite3')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            response['Content-Length'] = len(backup_data)

            return response

        finally:
            # Clean up temp file
            os.close(temp_fd)
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    except Exception as e:
        messages.error(request, f'Backup failed: {str(e)}')
        return redirect('admin:index')


@staff_member_required
def backup_dashboard(request):
    """
    Admin page showing backup options and database info.
    """
    db_path = Path(settings.DATABASES['default']['NAME'])

    # Get database info
    db_size = db_path.stat().st_size / (1024 * 1024) if db_path.exists() else 0
    db_modified = datetime.fromtimestamp(db_path.stat().st_mtime) if db_path.exists() else None

    # Get record counts
    from GBVC_database.models import Business, ProductionData

    context = {
        'db_path': db_path,
        'db_size_mb': round(db_size, 2),
        'db_modified': db_modified,
        'business_count': Business.objects.count(),
        'production_count': ProductionData.objects.count(),
        'title': 'Database Backup',
    }

    return render(request, 'admin/backup_dashboard.html', context)


class BusinessRegistrationView(View):
    """View for registering a new business"""
    template_name = 'registration/register.html'

    def get(self, request):
        """Display the business registration form"""
        if request.user.is_authenticated:
            messages.info(request, "You are already logged in.")
            return redirect('GBVC_database:dashboard')

        form = BusinessRegistrationForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        """Process the business registration form"""
        form = BusinessRegistrationForm(request.POST)

        if form.is_valid():
            try:
                business = form.save()
                login(request, business)
                messages.success(
                    request,
                    f"Welcome, {business.name}! Your business account has been created successfully."
                )
                return redirect('GBVC_database:dashboard')
            except Exception as e:
                logger.error(f"Business registration error: {e}")
                messages.error(request, "Registration failed. Please try again.")

        return render(request, self.template_name, {'form': form})


class ProductionDataView(LoginRequiredMixin, View):
    """Main view for handling production data form submission"""
    template_name = 'production/production_form.html'
    login_url = '/login/'

    STEP_ORDER = [
        'interlude_bush_clearing',
        'bush_clearing',
        'interlude_land_restoration',
        'land_restoration',
        'interlude_crop_farming',
        'crop_farming',
        'interlude_herbicide_application',
        'herbicide_application',
        'interlude_charcoal_production',
        'charcoal_production',
        'interlude_briquette_production',
        'briquette_production',
        'interlude_biochar_production',
        'biochar_production',
        'interlude_animal_feed_production',
        'animal_feed_production',
        'interlude_potato_production',
        'potato_production',
        'interlude_firewood_production',
        'firewood_production',
        'interlude_livestock_production',
        'livestock_production',
        'final_comments'
    ]

    # FIX #1: Added the missing livestock mapping
    INTERLUDE_TO_ACTIVITY_MAP = {
        'interlude_bush_clearing': 'bush_clearing',
        'interlude_land_restoration': 'land_restoration',
        'interlude_crop_farming': 'crop_farming',
        'interlude_charcoal_production': 'charcoal_production',
        'interlude_briquette_production': 'briquette_production',
        'interlude_biochar_production': 'biochar_production',
        'interlude_animal_feed_production': 'animal_feed_production',
        'interlude_potato_production': 'potato_production',
        'interlude_herbicide_application': 'herbicide_application',
        'interlude_firewood_production': 'firewood_production',
        'interlude_livestock_production': 'livestock_production',  # <-- THIS WAS MISSING!
    }


    INTERLUDE_TASK_NAMES = {
        'interlude_bush_clearing': 'Bush Clearing',
        'interlude_land_restoration': 'Land Restoration',
        'interlude_crop_farming': 'Crop Farming',
        'interlude_charcoal_production': 'Charcoal Production',
        'interlude_briquette_production': 'Briquette Production',
        'interlude_biochar_production': 'Biochar Production',
        'interlude_herbicide_application': 'Herbicide Application',
        'interlude_animal_feed_production': 'Animal Feed Production',
        'interlude_potato_production': 'Potato Production',
        'interlude_firewood_production': 'Firewood Production',
        'interlude_livestock_production': 'Livestock Production',
    }

    ACTIVITY_TO_STEP_MAP = {
        'clearing': ['interlude_bush_clearing'],
        'land_restoration': ['interlude_land_restoration'],
        'crop_farming': ['interlude_crop_farming'],
        'herbicide_application': ['interlude_herbicide_application'],
        'burning': ['interlude_charcoal_production'],
        'packaging_charcoal': ['interlude_charcoal_production'],
        'transporting': ['interlude_charcoal_production'],
        'sorting': ['interlude_charcoal_production'],
        'stacking': ['interlude_charcoal_production'],
        'cross_cutting': ['interlude_charcoal_production'],
        'briquettes': ['interlude_briquette_production'],
        'biochar': ['interlude_biochar_production'],
        'animal_feed': ['interlude_animal_feed_production'],
        'potato': ['interlude_potato_production'],
        'firewood': ['interlude_firewood_production'],
        'livestock_production': ['interlude_livestock_production'],
    }

    def _get_crop_farming_context(self, request, form, step, production_data_id, show_back_button=False,
                             harvest_formset=None, sales_formset=None, pest_form=None, disease_form=None,
                             initial_states=None):
        """Helper method to build crop farming context"""
        from django.forms import formset_factory

        # Create formsets if not provided
        if harvest_formset is None:
            HarvestFormSet = formset_factory(CropHarvestForm, extra=1, can_delete=True)
            harvest_formset = HarvestFormSet(prefix='harvest')

        if sales_formset is None:
            SalesFormSet = formset_factory(CropSaleForm, extra=1, can_delete=True)
            sales_formset = SalesFormSet(prefix='sales')

        if pest_form is None:
            pest_form = PestIdentificationForm(prefix='pest')

        if disease_form is None:
            disease_form = DiseaseIdentificationForm(prefix='disease')

        try:
            production_data = ProductionData.objects.get(
                id=production_data_id,
                business=request.user
            )
        except ProductionData.DoesNotExist:
            production_data = None

        context = {
            'crop_farming_form': form,
            'harvest_formset': harvest_formset,
            'sales_formset': sales_formset,
            'pest_form': pest_form,
            'disease_form': disease_form,
            'step': step,
            'production_data_id': production_data_id,
            'title': 'Crop Farming Activity',
            'business': request.user,
            'show_restart_button': True,
            'show_back_button': show_back_button,
            'template_name': 'production_forms/crop_farming_form.html',
        }

        if production_data:
            context.update({
                'current_step_number': self._get_step_number(step, production_data.activities),
                'total_steps': self._get_total_steps(production_data.activities),
            })

        if initial_states:
            context['initial_states'] = initial_states

        return context

    def _get_livestock_context(self, request, form, step, production_data_id, show_back_button=False,
                          initial_states=None):
        """Helper method to build livestock production context"""

        try:
            production_data = ProductionData.objects.get(
                id=production_data_id,
                business=request.user
            )
        except ProductionData.DoesNotExist:
            production_data = None

        context = {
            'livestock_form': form,
            'step': step,
            'production_data_id': production_data_id,
            'production_data': production_data,
            'title': 'Livestock Production Reporting',
            'business': request.user,
            'show_restart_button': True,
            'show_back_button': show_back_button,
            'template_name': 'production_forms/livestock_production_form.html',
        }

        if production_data:
            context.update({
                'current_step_number': self._get_step_number(step, production_data.activities),
                'total_steps': self._get_total_steps(production_data.activities),
            })

        if initial_states:
            context['initial_states'] = initial_states

        return context


    def handle_livestock_production_form(self, request):
        """Handle livestock production form submission"""
        production_data_id = request.session.get('production_data_id')
        if not production_data_id:
            messages.error(request, "Session expired. Please start over.")
            return redirect('GBVC_database:production_data_form')

        try:
            production_data = ProductionData.objects.get(
                id=production_data_id,
                business=request.user
            )
        except ProductionData.DoesNotExist:
            messages.error(request, "Production data not found. Starting a new report.")
            self._clear_invalid_session(request)
            return redirect('GBVC_database:production_data_form')

        if request.method == 'POST':
            form = LivestockProductionForm(request.POST, request.FILES)

            # Get conditional logic flags
            did_livestock_activity = request.POST.get('did_livestock_activity') == 'true'

            # Add current step to history
            step_history = request.session.get('step_history', [])
            if 'livestock_production' not in step_history:
                step_history.append('livestock_production')
                request.session['step_history'] = step_history

            # If no livestock activity this month, create minimal record and proceed
            if not did_livestock_activity:
                try:
                    # Create minimal record
                    livestock_production = LivestockProduction.objects.create(
                        production_data=production_data,
                        livestock_association='none',
                        auctions_attended=0,
                        animals_to_auction=0,
                        animals_sold_at_auction=False,
                        cows_sold_this_month=0,
                        average_selling_price=0,
                        total_revenue_sales=0,
                        total_income_this_month=0,
                        livestock_mortality=False,
                        association_meeting_held=False,
                        vaccinations_done=False,
                        new_animals_bought=False,
                        newborn_animals=False,
                        newborn_count=0,
                        meat_sales_done=False,
                        meat_sales_revenue=0,
                    )

                    # Mark step complete
                    completed_steps = request.session.get('completed_steps', [])
                    if 'livestock_production' not in completed_steps:
                        completed_steps.append('livestock_production')
                        request.session['completed_steps'] = completed_steps

                    messages.success(request, "Livestock production data saved successfully!")

                    return self._proceed_to_next_step(request, production_data, completed_steps)

                except Exception as e:
                    messages.error(request, f"An error occurred while saving: {str(e)}")
                    context = self._get_livestock_context(
                        request, form, 'livestock_production', production_data_id,
                        show_back_button=True, initial_states={'did_livestock_activity': did_livestock_activity}
                    )
                    return render(request, self.template_name, context)

            # Full validation if livestock activity was performed
            form_valid = form.is_valid()

            if form_valid:
                try:
                    livestock_production = form.save(production_data=production_data)

                    # Mark step complete
                    completed_steps = request.session.get('completed_steps', [])
                    if 'livestock_production' not in completed_steps:
                        completed_steps.append('livestock_production')
                        request.session['completed_steps'] = completed_steps

                    messages.success(request, "Livestock production data saved successfully!")

                    return self._proceed_to_next_step(request, production_data, completed_steps)

                except Exception as e:
                    messages.error(request, f"An error occurred while saving: {str(e)}")

            # Re-render with errors
            context = self._get_livestock_context(
                request, form, 'livestock_production', production_data_id,
                show_back_button=True, initial_states={'did_livestock_activity': did_livestock_activity}
            )
            return render(request, self.template_name, context)

        else:
            # GET request - render empty form
            form = LivestockProductionForm()
            context = self._get_livestock_context(
                request, form, 'livestock_production', production_data_id,
                show_back_button=True
            )
            return render(request, self.template_name, context)

    def _handle_crop_farming_form(self, request):
        """Handle crop farming form submission with simplified structure"""
        production_data_id = request.session.get('production_data_id')
        if not production_data_id:
            messages.error(request, "Session expired. Please start over.")
            return redirect('GBVC_database:production_data_form')

        try:
            production_data = ProductionData.objects.get(
                id=production_data_id,
                business=request.user
            )
        except ProductionData.DoesNotExist:
            messages.error(request, "Production data not found. Starting a new report.")
            self._clear_invalid_session(request)
            return redirect('GBVC_database:production_data_form')

        from django.forms import formset_factory
        HarvestFormSet = formset_factory(CropHarvestForm, extra=1, can_delete=True)
        SalesFormSet = formset_factory(CropSaleForm, extra=1, can_delete=True)

        if request.method == 'POST':
            form = CropFarmingForm(request.POST, request.FILES)
            harvest_formset = HarvestFormSet(request.POST, prefix='harvest')
            sales_formset = SalesFormSet(request.POST, prefix='sales')
            pest_form = PestIdentificationForm(request.POST, prefix='pest')
            disease_form = DiseaseIdentificationForm(request.POST, prefix='disease')

            harvested_today = request.POST.get('harvested_today') == 'true'
            sold_today = request.POST.get('sold_produce_today') == 'true'
            pests_observed = request.POST.get('pests_observed') == 'true'
            diseases_observed = request.POST.get('diseases_observed') == 'true'

            form_valid = form.is_valid()

            harvest_valid = True
            if harvested_today:
                harvest_valid = harvest_formset.is_valid()
                if harvest_valid:
                    valid_harvest_forms = [
                        h_form for h_form in harvest_formset
                        if h_form.cleaned_data and not h_form.cleaned_data.get('DELETE', False)
                    ]
                    if not valid_harvest_forms:
                        harvest_valid = False
                        messages.error(request, "Please add at least one harvest entry or select 'No' for harvesting.")

            sales_valid = True
            if sold_today:
                sales_valid = sales_formset.is_valid()
                if sales_valid:
                    valid_sales_forms = [
                        s_form for s_form in sales_formset
                        if s_form.cleaned_data and not s_form.cleaned_data.get('DELETE', False)
                    ]
                    if not valid_sales_forms:
                        sales_valid = False
                        messages.error(request, "Please add at least one sale entry or select 'No' for selling.")

            pest_valid = True
            if pests_observed:
                pest_valid = pest_form.is_valid()
                if pest_valid and not pest_form.cleaned_data.get('pests_identified'):
                    pest_valid = False
                    messages.error(request, "Please identify at least one pest or select 'No' for pest observation.")

            disease_valid = True
            if diseases_observed:
                disease_valid = disease_form.is_valid()
                if disease_valid and not disease_form.cleaned_data.get('diseases_identified'):
                    disease_valid = False
                    messages.error(request, "Please identify at least one disease or select 'No' for disease observation.")

            all_valid = form_valid and harvest_valid and sales_valid and pest_valid and disease_valid

            if all_valid:
                try:
                    crop_farming = form.save(production_data=production_data)

                    if harvested_today and harvest_formset.is_valid():
                        for h_form in harvest_formset:
                            if h_form.cleaned_data and not h_form.cleaned_data.get('DELETE', False):
                                harvest = h_form.save(commit=False)
                                harvest.crop_farming = crop_farming
                                harvest.save()

                    if sold_today and sales_formset.is_valid():
                        for s_form in sales_formset:
                            if s_form.cleaned_data and not s_form.cleaned_data.get('DELETE', False):
                                sale = s_form.save(commit=False)
                                sale.crop_farming = crop_farming
                                sale.save()

                    if pests_observed and pest_form.is_valid():
                        pests_data = pest_form.cleaned_data.get('pests_identified')
                        if pests_data:
                            crop_farming.pests_identified.set(pests_data)

                    if diseases_observed and disease_form.is_valid():
                        diseases_data = disease_form.cleaned_data.get('diseases_identified')
                        if diseases_data:
                            crop_farming.diseases_identified.set(diseases_data)

                    completed_steps = request.session.get('completed_steps', [])
                    if 'crop_farming' not in completed_steps:
                        completed_steps.append('crop_farming')
                        request.session['completed_steps'] = completed_steps

                    messages.success(request, "Crop farming data saved successfully!")

                    next_step = self._get_next_step(production_data.activities, completed_steps, request)
                    if next_step:
                        if next_step == 'final_comments':
                            return self._render_final_comments_form(request, production_data_id)
                        elif next_step.startswith('interlude_'):
                            return self._render_interlude_form(request, next_step, production_data_id)
                        elif next_step == 'crop_farming':
                            return self._get_crop_farming_context(request, CropFarmingForm(), next_step, production_data_id, True)
                        else:
                            next_form = self._get_form_for_step(next_step)
                            return render(request, self.template_name, {
                                'form': next_form,
                                'step': next_step,
                                'production_data_id': production_data_id,
                                'title': f'{next_step.replace("_", " ").title()} Form',
                                'business': request.user,
                                'current_step_number': self._get_step_number(next_step, production_data.activities),
                                'total_steps': self._get_total_steps(production_data.activities),
                                'show_restart_button': True,
                                'show_back_button': True
                            })
                    else:
                        return redirect('GBVC_database:production_data_success')

                except Exception as e:
                    messages.error(request, f"An error occurred while saving: {str(e)}")

            context = self._get_crop_farming_context(
                request,
                form,
                'crop_farming',
                production_data_id,
                show_back_button=True,
                harvest_formset=harvest_formset,
                sales_formset=sales_formset,
                pest_form=pest_form,
                disease_form=disease_form,
                initial_states={
                    'harvested_today': harvested_today,
                    'sold_produce_today': sold_today,
                    'pests_observed': pests_observed,
                    'diseases_observed': diseases_observed,
                }
            )
            return render(request, self.template_name, context)

        else:
            form = CropFarmingForm()
            harvest_formset = HarvestFormSet(prefix='harvest')
            sales_formset = SalesFormSet(prefix='sales')
            pest_form = PestIdentificationForm(prefix='pest')
            disease_form = DiseaseIdentificationForm(prefix='disease')

            context = self._get_crop_farming_context(
                request,
                form,
                'crop_farming',
                production_data_id,
                show_back_button=True,
                harvest_formset=harvest_formset,
                sales_formset=sales_formset,
                pest_form=pest_form,
                disease_form=disease_form
            )
            return render(request, self.template_name, context)

    def _get_herbicide_context(self, request, form, step, production_data_id, show_back_button=False,
                             initial_states=None):
        """Helper method to build herbicide application context"""

        try:
            production_data = ProductionData.objects.get(
                id=production_data_id,
                business=request.user
            )
        except ProductionData.DoesNotExist:
            production_data = None

        context = {
            'herbicide_form': form,
            'step': step,
            'production_data_id': production_data_id,
            'production_data': production_data,
            'title': 'Herbicide Application Activity',
            'business': request.user,
            'show_restart_button': True,
            'show_back_button': show_back_button,
            'template_name': 'production_forms/herbicide_appliction_form.html',
        }

        if production_data:
            context.update({
                'current_step_number': self._get_step_number(step, production_data.activities),
                'total_steps': self._get_total_steps(production_data.activities),
            })

        if initial_states:
            context['initial_states'] = initial_states

        return context


    def handle_herbicide_application_form(self, request):
        """Handle herbicide application form submission with simplified structure"""
        production_data_id = request.session.get('production_data_id')
        if not production_data_id:
            messages.error(request, "Session expired. Please start over.")
            return redirect('GBVC_database:production_data_form')

        try:
            production_data = ProductionData.objects.get(
                id=production_data_id,
                business=request.user
            )
        except ProductionData.DoesNotExist:
            messages.error(request, "Production data not found. Starting a new report.")
            self._clear_invalid_session(request)
            return redirect('GBVC_database:production_data_form')

        if request.method == 'POST':
            form = HerbicideApplicationForm(request.POST, request.FILES)
            applied_today = request.POST.get('applied_today') == 'true'

            step_history = request.session.get('step_history', [])
            if 'herbicide_application' not in step_history:
                step_history.append('herbicide_application')
                request.session['step_history'] = step_history

            if not applied_today:
                try:
                    herbicide_application = HerbicideApplication.objects.create(
                        production_data=production_data,
                        herbicide_types=[],
                        herbicide_amounts={},
                        invasive_species_targeted=[],
                        issues_experienced=False,
                        total_area_covered=0
                    )

                    completed_steps = request.session.get('completed_steps', [])
                    if 'herbicide_application' not in completed_steps:
                        completed_steps.append('herbicide_application')
                        request.session['completed_steps'] = completed_steps

                    messages.success(request, "Herbicide application data saved successfully!")
                    return self._proceed_to_next_step(request, production_data, completed_steps)

                except Exception as e:
                    messages.error(request, f"An error occurred while saving: {str(e)}")
                    context = self._get_herbicide_context(
                        request, form, 'herbicide_application', production_data_id,
                        show_back_button=True, initial_states={'applied_today': applied_today}
                    )
                    return render(request, self.template_name, context)

            else:
                form_valid = form.is_valid()

                herbicide_types = request.POST.getlist('herbicide_types')
                if not herbicide_types:
                    form.add_error(None, "Please select at least one herbicide type.")
                    form_valid = False

                invasive_species = request.POST.getlist('invasive_species_targeted')
                if not invasive_species:
                    form.add_error(None, "Please select at least one invasive species targeted.")
                    form_valid = False

                if form_valid:
                    try:
                        herbicide_application = form.save(production_data=production_data)

                        completed_steps = request.session.get('completed_steps', [])
                        if 'herbicide_application' not in completed_steps:
                            completed_steps.append('herbicide_application')
                            request.session['completed_steps'] = completed_steps

                        messages.success(request, "Herbicide application data saved successfully!")
                        return self._proceed_to_next_step(request, production_data, completed_steps)

                    except Exception as e:
                        messages.error(request, f"An error occurred while saving: {str(e)}")

                context = self._get_herbicide_context(
                    request, form, 'herbicide_application', production_data_id,
                    show_back_button=True, initial_states={'applied_today': applied_today}
                )
                return render(request, self.template_name, context)

        else:
            form = HerbicideApplicationForm()
            context = self._get_herbicide_context(
                request, form, 'herbicide_application', production_data_id,
                show_back_button=True
            )
            return render(request, self.template_name, context)


    def dispatch(self, request, *args, **kwargs):
        """Override dispatch to handle special actions"""
        if request.GET.get('action') == 'reset' or request.POST.get('action') == 'reset':
            return self._reset_session_and_redirect(request)

        if request.GET.get('action') == 'new' or request.POST.get('action') == 'new':
            return self._clear_session_and_start_new(request)

        if request.GET.get('action') == 'back' or request.POST.get('action') == 'back':
            return self._handle_back_action(request)

        return super().dispatch(request, *args, **kwargs)

    def _reset_session_and_redirect(self, request):
        """Clear all session data and redirect to fresh form"""
        session_keys_to_clear = [
            'production_data_id', 'completed_steps', 'impact_story',
            'other_comments', 'interlude_responses', 'step_history'
        ]
        for key in session_keys_to_clear:
            request.session.pop(key, None)

        messages.info(request, "Session cleared. Starting a new report.")
        return redirect('GBVC_database:production_data_form')

    def _clear_session_and_start_new(self, request):
        """Clear session and start completely fresh"""
        session_keys_to_clear = [
            'production_data_id', 'completed_steps', 'impact_story',
            'other_comments', 'interlude_responses', 'step_history'
        ]
        for key in session_keys_to_clear:
            request.session.pop(key, None)

        messages.success(request, "Ready to start a new report!")
        return redirect('GBVC_database:production_data_form')

    def _handle_back_action(self, request):
        """Handle going back to the previous step"""
        production_data_id = request.session.get('production_data_id')

        if not production_data_id:
            messages.warning(request, "No active session found. Starting fresh.")
            return redirect('GBVC_database:production_data_form')

        try:
            production_data = ProductionData.objects.get(
                id=production_data_id,
                business=request.user
            )
        except ProductionData.DoesNotExist:
            messages.error(request, "Production data not found. Starting a new report.")
            self._clear_invalid_session(request)
            return redirect('GBVC_database:production_data_form')

        step_history = request.session.get('step_history', [])
        completed_steps = request.session.get('completed_steps', [])

        if not step_history:
            messages.info(request, "Going back to the beginning.")
            return redirect('GBVC_database:production_data_form')

        previous_step = step_history.pop()
        request.session['step_history'] = step_history

        if previous_step in completed_steps:
            completed_steps.remove(previous_step)
            request.session['completed_steps'] = completed_steps

        interlude_responses = request.session.get('interlude_responses', {})
        for interlude_step, activity_step in self.INTERLUDE_TO_ACTIVITY_MAP.items():
            if activity_step == previous_step and interlude_step in interlude_responses:
                pass

        if previous_step == 'initial':
            return redirect('GBVC_database:production_data_form')
        elif previous_step == 'final_comments':
            return self._render_final_comments_form(request, production_data_id)
        elif previous_step.startswith('interlude_'):
            return self._render_interlude_form(request, previous_step, production_data_id)
        elif previous_step == 'crop_farming':
            form = self._get_form_for_step(previous_step)
            context = self._get_crop_farming_context(request, form, previous_step, production_data_id, len(step_history) > 0)
            return render(request, self.template_name, context)
        elif previous_step == 'livestock_production':
            form = self._get_form_for_step(previous_step)
            context = self._get_livestock_context(request, form, previous_step, production_data_id, len(step_history) > 0)
            return render(request, self.template_name, context)
        elif previous_step == 'herbicide_application':
            form = HerbicideApplicationForm()
            context = self._get_herbicide_context(request, form, previous_step, production_data_id, len(step_history) > 0)
            return render(request, self.template_name, context)
        else:
            form = self._get_form_for_step(previous_step)
            context = {
                'form': form,
                'step': previous_step,
                'production_data_id': production_data_id,
                'title': f'{previous_step.replace("_", " ").title()} Form',
                'business': request.user,
                'current_step_number': self._get_step_number(previous_step, production_data.activities),
                'total_steps': self._get_total_steps(production_data.activities),
                'show_restart_button': True,
                'show_back_button': len(step_history) > 0
            }
            return render(request, self.template_name, context)

    def get(self, request):
        """Display the initial production data form or continue from where left off"""
        production_data_id = request.session.get('production_data_id')
        completed_steps = request.session.get('completed_steps', [])

        if production_data_id:
            try:
                production_data = ProductionData.objects.get(
                    id=production_data_id,
                    business=request.user
                )

                next_step = self._get_next_step(production_data.activities, completed_steps, request)

                if next_step:
                    step_history = request.session.get('step_history', [])

                    if next_step == 'final_comments':
                        return self._render_final_comments_form(request, production_data_id)
                    elif next_step.startswith('interlude_'):
                        return self._render_interlude_form(request, next_step, production_data_id)
                    elif next_step == 'crop_farming':
                        form = self._get_form_for_step(next_step)
                        context = self._get_crop_farming_context(request, form, next_step, production_data_id, len(step_history) > 0)
                        return render(request, self.template_name, context)
                    elif next_step == 'livestock_production':
                        form = self._get_form_for_step(next_step)
                        context = self._get_livestock_context(request, form, next_step, production_data_id, len(step_history) > 0)
                        return render(request, self.template_name, context)
                    elif next_step == 'herbicide_application':
                        form = HerbicideApplicationForm()
                        context = self._get_herbicide_context(request, form, next_step, production_data_id, len(step_history) > 0)
                        return render(request, self.template_name, context)
                    else:
                        form = self._get_form_for_step(next_step)
                        context = {
                            'form': form,
                            'step': next_step,
                            'production_data_id': production_data_id,
                            'title': f'{next_step.replace("_", " ").title()} Form',
                            'business': request.user,
                            'current_step_number': self._get_step_number(next_step, production_data.activities),
                            'total_steps': self._get_total_steps(production_data.activities),
                            'show_restart_button': True,
                            'show_back_button': len(step_history) > 0
                        }
                        return render(request, self.template_name, context)
                else:
                    return redirect('GBVC_database:production_data_success')

            except ProductionData.DoesNotExist:
                messages.warning(request, "Previous session was invalid. Starting fresh.")
                session_keys_to_clear = [
                    'production_data_id', 'completed_steps', 'impact_story',
                    'other_comments', 'interlude_responses', 'step_history'
                ]
                for key in session_keys_to_clear:
                    request.session.pop(key, None)

        form = ProductionDataForm(business=request.user)
        context = {
            'form': form,
            'activities': ACTIVITY_CHOICES,
            'step': 'initial',
            'title': 'Production Data Form',
            'business': request.user,
            'show_restart_button': False,
            'show_back_button': False
        }

        return render(request, self.template_name, context)

    # FIX #2: Added livestock_production to the post method routing
    def post(self, request):
        step = request.POST.get('step', 'initial')

        try:
            if step == 'initial':
                return self._handle_initial_form(request)
            elif step == 'final_comments':
                return self._handle_final_comments(request)
            elif step.startswith('interlude_'):
                return self._handle_interlude_form(request, step)
            elif step == 'crop_farming':
                return self._handle_crop_farming_form(request)
            elif step == 'herbicide_application':
                return self._handle_herbicide_application_form(request)
            elif step == 'livestock_production':  # <-- ADDED THIS!
                return self.handle_livestock_production_form(request)
            else:
                return self._handle_activity_form(request, step)


        except Exception as e:
            logger.error(f"Form processing error in step {step}: {e}")
            messages.error(
                request,
                "An error occurred while processing your form. Please try again or start a new report."
            )

            session_keys_to_clear = [
                'production_data_id', 'completed_steps', 'impact_story',
                'other_comments', 'interlude_responses', 'step_history'
            ]
            for key in session_keys_to_clear:
                request.session.pop(key, None)

            return redirect('GBVC_database:production_data_form')

    def _handle_initial_form(self, request):
        """Handle the initial form submission"""
        form_data = request.POST.copy()
        form_data.pop('impact_story', None)
        form_data.pop('other_comments', None)

        form = ProductionDataForm(form_data, request.FILES, business=request.user)

        if form.is_valid():
            try:
                production_data = form.save(commit=False)
                production_data.impact_story = ""
                production_data.other_comments = ""
                production_data.save()
                form.save_m2m()

                request.session['production_data_id'] = production_data.id
                request.session['completed_steps'] = []
                request.session['interlude_responses'] = {}
                request.session['step_history'] = ['initial']

                request.session['impact_story'] = request.POST.get('impact_story', '').strip()
                request.session['other_comments'] = request.POST.get('other_comments', '').strip()

                next_step = self._get_next_step(production_data.activities, [], request)

                if next_step:
                    if next_step == 'final_comments':
                        return self._render_final_comments_form(request, production_data.id)
                    elif next_step.startswith('interlude_'):
                        return self._render_interlude_form(request, next_step, production_data.id)
                    elif next_step == 'crop_farming':
                        form = self._get_form_for_step(next_step)
                        context = self._get_crop_farming_context(request, form, next_step, production_data.id, True)
                        return render(request, self.template_name, context)
                    elif next_step == 'livestock_production':
                        form = self._get_form_for_step(next_step)
                        context = self._get_livestock_context(request, form, next_step, production_data.id, True)
                        return render(request, self.template_name, context)
                    elif next_step == 'herbicide_application':
                        form = HerbicideApplicationForm()
                        context = self._get_herbicide_context(request, form, next_step, production_data.id, True)
                        return render(request, self.template_name, context)
                    else:
                        form = self._get_form_for_step(next_step)
                        context = {
                            'form': form,
                            'step': next_step,
                            'production_data_id': production_data.id,
                            'title': f'{next_step.replace("_", " ").title()} Form',
                            'business': request.user,
                            'current_step_number': self._get_step_number(next_step, production_data.activities),
                            'total_steps': self._get_total_steps(production_data.activities),
                            'show_restart_button': True,
                            'show_back_button': True
                        }
                        return render(request, self.template_name, context)
                else:
                    return self._render_final_comments_form(request, production_data.id)

            except Exception as e:
                logger.error(f"Initial form save error: {e}")
                messages.error(request, "Failed to save your data. Please try again.")
                session_keys_to_clear = [
                    'production_data_id', 'completed_steps', 'impact_story',
                    'other_comments', 'interlude_responses', 'step_history'
                ]
                for key in session_keys_to_clear:
                    request.session.pop(key, None)

        context = {
            'form': form,
            'activities': ACTIVITY_CHOICES,
            'step': 'initial',
            'title': 'Production Data Form',
            'business': request.user,
            'show_restart_button': False,
            'show_back_button': False
        }
        return render(request, self.template_name, context)

    def _handle_interlude_form(self, request, step):
        """Handle interlude form submission"""
        production_data_id = request.session.get('production_data_id')

        if not production_data_id:
            messages.error(request, "Session expired. Please start over.")
            return redirect('GBVC_database:production_data_form')

        try:
            production_data = ProductionData.objects.get(
                id=production_data_id,
                business=request.user
            )
        except ProductionData.DoesNotExist:
            messages.error(request, "Production data not found. Starting a new report.")
            self._clear_invalid_session(request)
            return redirect('GBVC_database:production_data_form')

        step_history = request.session.get('step_history', [])
        if step not in step_history:
            step_history.append(step)
            request.session['step_history'] = step_history

        performed_task = request.POST.get('performed_task') == 'yes'

        interlude_responses = request.session.get('interlude_responses', {})
        interlude_responses[step] = performed_task
        request.session['interlude_responses'] = interlude_responses

        completed_steps = request.session.get('completed_steps', [])
        if step not in completed_steps:
            completed_steps.append(step)
            request.session['completed_steps'] = completed_steps

        if performed_task:
            activity_step = self.INTERLUDE_TO_ACTIVITY_MAP.get(step)
            if activity_step:
                if activity_step == 'crop_farming':
                    form = self._get_form_for_step(activity_step)
                    context = self._get_crop_farming_context(request, form, activity_step, production_data_id, True)
                    return render(request, self.template_name, context)
                elif activity_step == 'livestock_production':
                    form = self._get_form_for_step(activity_step)
                    context = self._get_livestock_context(request, form, activity_step, production_data_id, True)
                    return render(request, self.template_name, context)
                elif activity_step == 'herbicide_application':
                    form = HerbicideApplicationForm()
                    context = self._get_herbicide_context(request, form, activity_step, production_data_id, True)
                    return render(request, self.template_name, context)
                else:
                    form = self._get_form_for_step(activity_step)
                    context = {
                        'form': form,
                        'step': activity_step,
                        'production_data_id': production_data_id,
                        'title': f'{activity_step.replace("_", " ").title()} Form',
                        'business': request.user,
                        'current_step_number': self._get_step_number(activity_step, production_data.activities),
                        'total_steps': self._get_total_steps(production_data.activities),
                        'show_restart_button': True,
                        'show_back_button': True
                    }
                    return render(request, self.template_name, context)

        next_step = self._get_next_step(production_data.activities, completed_steps, request)

        if next_step:
            if next_step == 'final_comments':
                return self._render_final_comments_form(request, production_data_id)
            elif next_step.startswith('interlude_'):
                return self._render_interlude_form(request, next_step, production_data_id)
            elif next_step == 'crop_farming':
                form = self._get_form_for_step(next_step)
                context = self._get_crop_farming_context(request, form, next_step, production_data_id, True)
                return render(request, self.template_name, context)
            elif next_step == 'livestock_production':
                form = self._get_form_for_step(next_step)
                context = self._get_livestock_context(request, form, next_step, production_data_id, True)
                return render(request, self.template_name, context)
            elif next_step == 'herbicide_application':
                form = HerbicideApplicationForm()
                context = self._get_herbicide_context(request, form, next_step, production_data_id, True)
                return render(request, self.template_name, context)
            else:
                form = self._get_form_for_step(next_step)
                context = {
                    'form': form,
                    'step': next_step,
                    'production_data_id': production_data_id,
                    'title': f'{next_step.replace("_", " ").title()} Form',
                    'business': request.user,
                    'current_step_number': self._get_step_number(next_step, production_data.activities),
                    'total_steps': self._get_total_steps(production_data.activities),
                    'show_restart_button': True,
                    'show_back_button': True
                }
                return render(request, self.template_name, context)
        else:
            return redirect('GBVC_database:production_data_success')

    def _handle_activity_form(self, request, step):
        """Handle activity-specific form submission"""
        production_data_id = request.session.get('production_data_id') or request.POST.get('production_data_id')

        if not production_data_id:
            messages.error(request, "Session expired. Please start over.")
            return redirect('GBVC_database:production_data_form')

        try:
            production_data = ProductionData.objects.get(
                id=production_data_id,
                business=request.user
            )
        except ProductionData.DoesNotExist:
            messages.error(request, "Production data not found. Starting a new report.")
            self._clear_invalid_session(request)
            return redirect('GBVC_database:production_data_form')

        step_history = request.session.get('step_history', [])
        if step not in step_history:
            step_history.append(step)
            request.session['step_history'] = step_history

        form = self._get_form_instance(step, request.POST, request.FILES)

        if form.is_valid():
            try:
                form.save(production_data=production_data)

                completed_steps = request.session.get('completed_steps', [])
                if step not in completed_steps:
                    completed_steps.append(step)
                    request.session['completed_steps'] = completed_steps

                next_step = self._get_next_step(production_data.activities, completed_steps, request)

                if next_step:
                    if next_step == 'final_comments':
                        return self._render_final_comments_form(request, production_data_id)

                    elif next_step.startswith('interlude_'):
                        return self._render_interlude_form(request, next_step, production_data_id)

                    elif next_step == 'crop_farming':
                        next_form = self._get_form_for_step(next_step)
                        context = self._get_crop_farming_context(request, next_form, next_step, production_data_id, True)
                        return render(request, self.template_name, context)

                    elif next_step == 'livestock_production':
                        next_form = self._get_form_for_step(next_step)
                        context = self._get_livestock_context(request, next_form, next_step, production_data_id, True)
                        return render(request, self.template_name, context)

                    elif next_step == 'herbicide_application':
                        form = HerbicideApplicationForm()
                        context = self._get_herbicide_context(request, form, next_step, production_data_id, True)
                        return render(request, self.template_name, context)

                    else:
                        next_form = self._get_form_for_step(next_step)
                        context = {
                            'form': next_form,
                            'step': next_step,
                            'production_data_id': production_data_id,
                            'title': f'{next_step.replace("_", " ").title()} Form',
                            'business': request.user,
                            'current_step_number': self._get_step_number(next_step, production_data.activities),
                            'total_steps': self._get_total_steps(production_data.activities),
                            'show_restart_button': True,
                            'show_back_button': True
                        }
                        return render(request, self.template_name, context)
                else:
                    return redirect('GBVC_database:production_data_success')

            except Exception as e:
                logger.error(f"Activity form save error for step {step}: {e}")
                messages.error(request, "Failed to save form data. Please try again.")

        if step == 'crop_farming':
            context = self._get_crop_farming_context(request, form, step, production_data_id, True)
        elif step == 'livestock_production':
            context = self._get_livestock_context(request, form, step, production_data_id, True)
        else:
            context = {
                'form': form,
                'step': step,
                'production_data_id': production_data_id,
                'title': f'{step.replace("_", " ").title()} Form',
                'business': request.user,
                'current_step_number': self._get_step_number(step, production_data.activities),
                'total_steps': self._get_total_steps(production_data.activities),
                'show_restart_button': True,
                'show_back_button': True
            }

        return render(request, self.template_name, context)

    def _handle_final_comments(self, request):
        """Handle the final comments form"""
        production_data_id = request.session.get('production_data_id')

        if not production_data_id:
            messages.error(request, "Session expired. Please start over.")
            return redirect('GBVC_database:production_data_form')

        try:
            production_data = ProductionData.objects.get(
                id=production_data_id,
                business=request.user
            )
        except ProductionData.DoesNotExist:
            messages.error(request, "Production data not found. Starting a new report.")
            self._clear_invalid_session(request)
            return redirect('GBVC_database:production_data_form')

        try:
            impact_story = request.POST.get('impact_story', '').strip()
            other_comments = request.POST.get('other_comments', '').strip()

            production_data.impact_story = impact_story
            production_data.other_comments = other_comments
            production_data.save()

            # Handle the PPE photo upload
            if request.FILES.get('ppe_photo'):
                safety_form = SafetyEquipmentForm(request.POST, request.FILES)
                if safety_form.is_valid():
                    safety_form.save(production_data=production_data)
                else:
                    # Log errors but don't block submission
                    logger.warning(f"Safety equipment form errors: {safety_form.errors}")

            # Clear session data after successful submission
            session_keys_to_clear = [
                'production_data_id', 'completed_steps', 'impact_story',
                'other_comments', 'interlude_responses', 'step_history'
            ]
            for key in session_keys_to_clear:
                request.session.pop(key, None)

            messages.success(request, "Production data submitted successfully!")
            return redirect('GBVC_database:production_data_success')

        except Exception as e:
            logger.error(f"Final comments save error: {e}")
            messages.error(request, "Failed to save final comments. Please try again.")
            return self._render_final_comments_form(request, production_data_id)

    def _render_interlude_form(self, request, step, production_data_id):
        """Render an interlude form asking if user performed a specific task"""
        task_name = self.INTERLUDE_TASK_NAMES.get(
            step,
            step.replace('interlude_', '').replace('_', ' ').title()
        )

        try:
            production_data = ProductionData.objects.get(
                id=production_data_id,
                business=request.user
            )
        except ProductionData.DoesNotExist:
            messages.error(request, "Production data not found. Starting a new report.")
            self._clear_invalid_session(request)
            return redirect('GBVC_database:production_data_form')

        step_history = request.session.get('step_history', [])

        context = {
            'step': step,
            'production_data_id': production_data_id,
            'title': f'Did you perform {task_name} today?',
            'task_name': task_name,
            'business': request.user,
            'current_step_number': self._get_step_number(step, production_data.activities),
            'total_steps': self._get_total_steps(production_data.activities),
            'show_restart_button': True,
            'show_back_button': len(step_history) > 0
        }
        return render(request, self.template_name, context)

    def _render_final_comments_form(self, request, production_data_id):
        """Render the final comments form"""
        impact_story = request.session.get('impact_story', '')
        other_comments = request.session.get('other_comments', '')

        try:
            production_data = ProductionData.objects.get(
                id=production_data_id,
                business=request.user
            )
        except ProductionData.DoesNotExist:
            messages.error(request, "Production data not found. Starting a new report.")
            self._clear_invalid_session(request)
            return redirect('GBVC_database:production_data_form')

        step_history = request.session.get('step_history', [])

        context = {
            'step': 'final_comments',
            'production_data_id': production_data_id,
            'title': 'Final Comments',
            'business': request.user,
            'impact_story': impact_story,
            'other_comments': other_comments,
            'current_step_number': self._get_total_steps(production_data.activities),
            'total_steps': self._get_total_steps(production_data.activities),
            'show_restart_button': True,
            'show_back_button': len(step_history) > 0
        }
        return render(request, self.template_name, context)

    def _get_next_step(self, activities, completed_steps, request):
        """Determine the next step based on selected activities and completed steps"""
        if hasattr(activities, 'all'):
            activity_objects = activities.all()
            activity_codes = [
                activity.code if hasattr(activity, 'code') else str(activity)
                for activity in activity_objects
            ]
        elif isinstance(activities, (list, tuple)):
            activity_codes = [
                activity.code if hasattr(activity, 'code') else str(activity)
                for activity in activities
            ]
        else:
            activity_codes = [str(activities)]

        required_steps = set()

        for activity_code in activity_codes:
            if activity_code in self.ACTIVITY_TO_STEP_MAP:
                for step in self.ACTIVITY_TO_STEP_MAP[activity_code]:
                    required_steps.add(step)
                    if step in self.INTERLUDE_TO_ACTIVITY_MAP:
                        required_steps.add(self.INTERLUDE_TO_ACTIVITY_MAP[step])

        # FIX #3: Added livestock to this list
        all_interlude_steps = [
            'interlude_bush_clearing',
            'interlude_land_restoration',
            'interlude_crop_farming',
            'interlude_herbicide_application',
            'interlude_charcoal_production',
            'interlude_briquette_production',
            'interlude_biochar_production',
            'interlude_animal_feed_production',
            'interlude_potato_production',
            'interlude_firewood_production',
            'interlude_livestock_production',  # <-- ADDED THIS!
        ]

        for step in self.STEP_ORDER:
            if step == 'final_comments':
                all_relevant_interludes_done = True
                for interlude_step in all_interlude_steps:
                    if interlude_step not in completed_steps:
                        all_relevant_interludes_done = False
                        break

                if all_relevant_interludes_done:
                    return 'final_comments'
                else:
                    continue

            elif step.startswith('interlude_') and step not in completed_steps:
                return step

            elif not step.startswith('interlude_') and step in required_steps and step not in completed_steps:
                interlude_step = f"interlude_{step}"
                interlude_responses = request.session.get('interlude_responses', {})

                if interlude_step in completed_steps:
                    if interlude_responses.get(interlude_step, False):
                        return step

        return 'final_comments'

    def _get_step_number(self, current_step, activities):
        """Get the current step number for progress indication"""
        if hasattr(activities, 'all'):
            activity_objects = activities.all()
            activity_codes = [
                activity.code if hasattr(activity, 'code') else str(activity)
                for activity in activity_objects
            ]
        elif isinstance(activities, (list, tuple)):
            activity_codes = [
                activity.code if hasattr(activity, 'code') else str(activity)
                for activity in activities
            ]
        else:
            activity_codes = [str(activities)]

        required_steps = []
        for step in self.STEP_ORDER:
            if step == 'final_comments':
                required_steps.append(step)
                break
            elif step.startswith('interlude_'):
                for activity_code in activity_codes:
                    if (activity_code in self.ACTIVITY_TO_STEP_MAP and
                        step in self.ACTIVITY_TO_STEP_MAP[activity_code]):
                        required_steps.append(step)
                        break
            else:
                if step in [
                    self.INTERLUDE_TO_ACTIVITY_MAP.get(s)
                    for s in required_steps
                    if s.startswith('interlude_')
                ]:
                    required_steps.append(step)

        try:
            return required_steps.index(current_step) + 1
        except ValueError:
            return 1

    def _proceed_to_next_step(self, request, production_data, completed_steps):
        """Helper method to proceed to the next step in the workflow"""
        next_step = self._get_next_step(production_data.activities, completed_steps, request)

        if next_step:
            if next_step == 'final_comments':
                return self._render_final_comments_form(request, production_data.id)

            elif next_step.startswith('interlude_'):
                return self._render_interlude_form(request, next_step, production_data.id)

            elif next_step == 'crop_farming':
                next_form = self._get_form_for_step(next_step)
                context = self._get_crop_farming_context(request, next_form, next_step, production_data.id, True)
                return render(request, self.template_name, context)

            elif next_step == 'livestock_production':
                next_form = self._get_form_for_step(next_step)
                context = self._get_livestock_context(request, next_form, next_step, production_data.id, True)
                return render(request, self.template_name, context)

            elif next_step == 'herbicide_application':
                form = HerbicideApplicationForm()
                context = self._get_herbicide_context(request, form, next_step, production_data.id, True)
                return render(request, self.template_name, context)

            else:
                next_form = self._get_form_for_step(next_step)
                context = {
                    'form': next_form,
                    'step': next_step,
                    'production_data_id': production_data.id,
                    'title': f'{next_step.replace("_", " ").title()} Form',
                    'business': request.user,
                    'current_step_number': self._get_step_number(next_step, production_data.activities),
                    'total_steps': self._get_total_steps(production_data.activities),
                    'show_restart_button': True,
                    'show_back_button': True
                }
                return render(request, self.template_name, context)
        else:
            return redirect('GBVC_database:production_data_success')

    def _get_total_steps(self, activities):
        """Get the total number of steps for progress indication"""
        if hasattr(activities, 'all'):
            activity_objects = activities.all()
            activity_codes = [
                activity.code if hasattr(activity, 'code') else str(activity)
                for activity in activity_objects
            ]
        elif isinstance(activities, (list, tuple)):
            activity_codes = [
                activity.code if hasattr(activity, 'code') else str(activity)
                for activity in activities
            ]
        else:
            activity_codes = [str(activities)]

        required_steps = set()
        for activity_code in activity_codes:
            if activity_code in self.ACTIVITY_TO_STEP_MAP:
                for step in self.ACTIVITY_TO_STEP_MAP[activity_code]:
                    required_steps.add(step)
                    if step in self.INTERLUDE_TO_ACTIVITY_MAP:
                        required_steps.add(self.INTERLUDE_TO_ACTIVITY_MAP[step])

        required_steps.add('final_comments')

        return len(required_steps)

    # FIX #4: Changed 'livestock_farming' to 'livestock_production'
    def _get_form_for_step(self, step):
        """Get the appropriate form class for a given step"""
        if step == 'crop_farming':
            return CropFarmingForm()

        form_mapping = {
            'bush_clearing': BushClearingForm,
            'land_restoration': LandRestorationForm,
            'crop_farming': CropFarmingForm,
            'livestock_production': LivestockProductionForm,  # <-- FIXED: was 'livestock_farming'
            'herbicide_application': HerbicideApplicationForm,
            'charcoal_production': CharcoalProductionForm,
            'briquette_production': BriquetteProductionForm,
            'biochar_production': BiocharProductionForm,
            'animal_feed_production': AnimalFeedProductionForm,
            'potato_production': PotatoProductionForm,
            'firewood_production': FirewoodProductionForm,
            'safety_equipment': SafetyEquipmentForm,
        }

        form_class = form_mapping.get(step)
        if form_class:
            try:
                return form_class()
            except Exception as e:
                logger.error(f"Error instantiating form for step {step}: {e}")
                return None
        else:
            logger.error(f"No form mapping found for step: {step}")
            return None

    # FIX #5: Changed 'livestock_farming' to 'livestock_production'
    def _get_form_instance(self, step, data=None, files=None):
        """Get form instance with data for validation"""
        form_mapping = {
            'bush_clearing': BushClearingForm,
            'land_restoration': LandRestorationForm,
            'crop_farming': CropFarmingForm,
            'livestock_production': LivestockProductionForm,  # <-- FIXED: was 'livestock_farming'
            'herbicide_application': HerbicideApplicationForm,
            'charcoal_production': CharcoalProductionForm,
            'briquette_production': BriquetteProductionForm,
            'biochar_production': BiocharProductionForm,
            'animal_feed_production': AnimalFeedProductionForm,
            'potato_production': PotatoProductionForm,
            'firewood_production': FirewoodProductionForm,
            'safety_equipment': SafetyEquipmentForm,
        }

        form_class = form_mapping.get(step)
        if form_class:
            return form_class(data, files) if data else form_class()
        else:
            logger.error(f"No form mapping found for step: {step}")
            return None

    def _clear_invalid_session(self, request):
        """Clear all session data when invalid state is detected"""
        session_keys_to_clear = [
            'production_data_id',
            'completed_steps',
            'impact_story',
            'other_comments',
            'interlude_responses',
            'step_history'
        ]
        for key in session_keys_to_clear:
            request.session.pop(key, None)

        request.session.modified = True
class StartNewReportView(LoginRequiredMixin, View):
    """Handle starting a new report via AJAX or regular request"""

    def post(self, request):
        """Clear session and confirm new report started"""
        session_keys_to_clear = [
            'production_data_id',
            'completed_steps',
            'impact_story',
            'other_comments',
            'interlude_responses'
        ]

        for key in session_keys_to_clear:
            request.session.pop(key, None)

        # Force session save
        request.session.modified = True

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'status': 'success',
                'message': 'Session cleared. Ready to start new report.',
                'redirect_url': reverse('GBVC_database:production_data_form')
            })
        else:
            messages.success(request, "Ready to start a new report!")
            return redirect('GBVC_database:production_data_form')

    def get(self, request):
        """Handle GET request to start new report"""
        return self.post(request)


class GetBusinessesView(View):
    """AJAX view to fetch businesses by province"""

    def get(self, request):
        province_id = request.GET.get('province')
        if province_id:
            businesses = Business.objects.filter(province=province_id).values('id', 'name')
            return JsonResponse(list(businesses), safe=False)
        return JsonResponse([], safe=False)


class DashboardView(LoginRequiredMixin, View):
    """Main dashboard view for production system"""
    template_name = 'production/dashboard.html'
    login_url = '/login/'

    def get(self, request):
        """Display the production dashboard"""
        user = request.user

        # Ensure user is properly authenticated
        if not user.is_authenticated:
            return redirect(self.login_url)

        # Get current month statistics
        current_month = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        next_month = (current_month.replace(day=28) + timedelta(days=4)).replace(day=1)

        # Calculate dashboard statistics
        reports_this_month = ProductionData.objects.filter(
            business=user,
            created_at__gte=current_month,
            created_at__lt=next_month
        ).count()

        # Count active projects (unique activities this month)
        active_projects = ProductionData.objects.filter(
            business=user,
            created_at__gte=current_month,
            created_at__lt=next_month
        ).values('activities__name').distinct().count()

        # If no activities relationship, try with a different field
        if active_projects == 0:
            # Fallback to count unique other_activity values
            active_projects = ProductionData.objects.filter(
                business=user,
                created_at__gte=current_month,
                created_at__lt=next_month,
                other_activity__isnull=False
            ).exclude(other_activity='').values('other_activity').distinct().count()

        # Calculate completion rate (reports with all required fields filled)
        total_reports = ProductionData.objects.filter(business=user).count()

        # Count reports that have non-null and non-empty required fields
        completed_reports = ProductionData.objects.filter(
            business=user,
            impact_comment__isnull=False,  # ImpactComment relationship exists
            other_activity__isnull=False   # other_activity field exists
        ).exclude(
            other_activity=''  # other_activity is not empty
        ).count()

        completion_rate = 0
        if total_reports > 0:
            completion_rate = round((completed_reports / total_reports) * 100)

        # Get recent activity (last 5 reports)
        recent_reports = ProductionData.objects.filter(
            business=user
        ).select_related('business').prefetch_related('activities').order_by('-created_at')[:5]

        # Process recent reports for display
        '''recent_activities = []
        for report in recent_reports:
            # Get primary activity name
            activity_name = None
            if hasattr(report, 'activities') and report.activities.exists():
                activity_name = report.activities.first().name
            elif report.other_activity:
                activity_name = report.other_activity

            recent_activities.append({
                'title': f"{activity_name or 'Production Report'} Report",
                'created_at': report.created_at,
                'icon': self._get_activity_icon(activity_name),
                'status_color': self._get_activity_color(activity_name).replace('bg-', ''),
                'activity_name': activity_nam
            })e'''

        context = {
            'title': 'Production Dashboard',
            'business': user,  # Changed from business to user for consistency
            'stats': {
                'reports_this_month': reports_this_month,
                'active_projects': active_projects,
                'completion_rate': completion_rate
            },
            """'recent_activities': recent_activities,"""
            'current_month': current_month.strftime('%B %Y'),
        }

        return render(request, self.template_name, context)

    def _get_activity_icon(self, activity_name):
        """Get appropriate icon class for activity"""
        # Added safety check for None activity_name
        if not activity_name:
            return 'check'

        icon_mapping = {
            'Bush Clearing': 'tree',
            'Charcoal Production': 'fire',
            'Briquette Production': 'cubes',
            'Biochar Production': 'seedling',
            'Animal Feed Production': 'paw',
            'Potato Production': 'leaf',
            'Firewood Production': 'fire-alt',
        }
        return icon_mapping.get(activity_name, 'check')

    def _get_activity_color(self, activity_name):
        """Get appropriate color class for activity"""
        # Added safety check for None activity_name
        if not activity_name:
            return 'success'

        color_mapping = {
            'Bush Clearing': 'secondary',
            'Charcoal Production': 'info',
            'Briquette Production': 'warning',
            'Biochar Production': 'success',
            'Animal Feed Production': 'primary',
            'Potato Production': 'success',
            'Firewood Production': 'danger',
        }
        return color_mapping.get(activity_name, 'success')


class PreviousReportsView(LoginRequiredMixin, View):
    """View for displaying and managing previous production reports"""
    template_name = 'production/previous_reports.html'
    login_url = '/login/'
    paginate_by = 10

    def get(self, request):
        """Display previous reports with filtering and pagination"""
        business = request.user

        # Get query parameters for filtering
        activity_filter = request.GET.get('activity', '')
        date_from = request.GET.get('date_from', '')
        date_to = request.GET.get('date_to', '')
        search_query = request.GET.get('search', '')

        # Start with all reports for the business
        reports = ProductionData.objects.filter(
            business=business
        ).select_related('business').prefetch_related('activities').order_by('-created_at')

        # Apply filters
        if activity_filter:
            reports = reports.filter(activities__code=activity_filter)

        if date_from:
            try:
                from_date = datetime.strptime(date_from, '%Y-%m-%d').date()
                reports = reports.filter(created_at__date__gte=from_date)
            except ValueError:
                messages.warning(request, "Invalid 'from' date format. Please use YYYY-MM-DD.")

        if date_to:
            try:
                to_date = datetime.strptime(date_to, '%Y-%m-%d').date()
                reports = reports.filter(created_at__date__lte=to_date)
            except ValueError:
                messages.warning(request, "Invalid 'to' date format. Please use YYYY-MM-DD.")

        if search_query:
            reports = reports.filter(
                Q(impact_story__icontains=search_query) |
                Q(other_comments__icontains=search_query) |
                Q(activities__name__icontains=search_query)
            ).distinct()

        # Pagination
        paginator = Paginator(reports, self.paginate_by)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)

        # Get activity choices for filter dropdown
        activity_choices = [
            {'code': choice[0], 'name': choice[1]}
            for choice in ACTIVITY_CHOICES
        ]
        from django.db import models
        from django.shortcuts import get_object_or_404, redirect
        # Calculate summary statistics
        total_reports = reports.count()
        date_range = reports.aggregate(
            earliest=models.Min('created_at'),
            latest=models.Max('created_at')
        )

        context = {
            'title': 'Previous Reports',
            'business': business,
            'page_obj': page_obj,
            'reports': page_obj.object_list,
            'activity_choices': activity_choices,
            'filters': {
                'activity': activity_filter,
                'date_from': date_from,
                'date_to': date_to,
                'search': search_query,
            },
            'stats': {
                'total_reports': total_reports,
                'date_range': date_range,
            },
            'has_reports': total_reports > 0,
        }

        return render(request, self.template_name, context)

    def post(self, request):
        """Handle report actions (delete, duplicate, etc.)"""
        action = request.POST.get('action')
        report_id = request.POST.get('report_id')

        if not report_id:
            messages.error(request, "No report specified.")
            return redirect('GBVC_database:previous_reports')

        try:
            report = get_object_or_404(
                ProductionData,
                id=report_id,
                business=request.user
            )

            if action == 'delete':
                report_date = report.created_at.strftime('%Y-%m-%d %H:%M')
                report.delete()
                messages.success(
                    request,
                    f"Report from {report_date} has been deleted successfully."
                )

            elif action == 'duplicate':
                # Create a duplicate report
                original_id = report.id
                original_activities = list(report.activities.all())

                # Clear primary key to create new instance
                report.pk = None
                report.created_at = timezone.now()
                report.save()

                # Add back the activities
                report.activities.set(original_activities)

                messages.success(
                    request,
                    f"Report duplicated successfully. You can now edit the new report."
                )

                # Redirect to edit the new report
                return redirect('GBVC_database:edit_report', report_id=report.id)

            else:
                messages.error(request, "Invalid action specified.")

        except Exception as e:
            logger.error(f"Error processing report action {action}: {e}")
            messages.error(request, "An error occurred while processing your request.")

        return redirect('GBVC_database:previous_reports')


class AnalyticsView(LoginRequiredMixin, View):
    """View for displaying production analytics and insights"""
    template_name = 'production/analytics.html'
    login_url = '/login/'

    def get(self, request):
        """Display analytics dashboard with charts and insights"""
        business = request.user

        # Get date range for analysis (default to last 6 months)
        end_date = timezone.now()
        start_date = end_date - timedelta(days=180)

        # Allow custom date range from query parameters
        custom_start = request.GET.get('start_date')
        custom_end = request.GET.get('end_date')

        if custom_start:
            try:
                start_date = datetime.strptime(custom_start, '%Y-%m-%d')
                start_date = timezone.make_aware(start_date)
            except ValueError:
                messages.warning(request, "Invalid start date format.")

        if custom_end:
            try:
                end_date = datetime.strptime(custom_end, '%Y-%m-%d')
                end_date = timezone.make_aware(end_date) + timedelta(days=1)
            except ValueError:
                messages.warning(request, "Invalid end date format.")

        # Get all reports in date range
        reports = ProductionData.objects.filter(
            business=business,
            created_at__gte=start_date,
            created_at__lt=end_date
        ).select_related('business').prefetch_related('activities')

        # Calculate basic statistics
        total_reports = reports.count()

        # Activity breakdown
        activity_stats = {}
        for report in reports:
            for activity in report.activities.all():
                activity_name = activity.name
                if activity_name not in activity_stats:
                    activity_stats[activity_name] = 0
                activity_stats[activity_name] += 1

        # Monthly report trends
        monthly_data = {}
        for report in reports:
            month_key = report.created_at.strftime('%Y-%m')
            if month_key not in monthly_data:
                monthly_data[month_key] = 0
            monthly_data[month_key] += 1

        # Sort monthly data
        sorted_months = sorted(monthly_data.items())

        # Calculate productivity metrics
        avg_reports_per_month = 0
        if len(sorted_months) > 0:
            total_months = len(sorted_months)
            avg_reports_per_month = round(total_reports / total_months, 1)

        # Most active day of week
        weekday_stats = {i: 0 for i in range(7)}  # 0=Monday, 6=Sunday
        for report in reports:
            weekday = report.created_at.weekday()
            weekday_stats[weekday] += 1

        most_active_weekday = max(weekday_stats, key=weekday_stats.get)
        weekday_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        most_active_day_name = weekday_names[most_active_weekday]

        # Recent performance (last 30 days vs previous 30 days)
        last_30_days = timezone.now() - timedelta(days=30)
        previous_30_days = timezone.now() - timedelta(days=60)

        recent_reports = reports.filter(created_at__gte=last_30_days).count()
        previous_reports = reports.filter(
            created_at__gte=previous_30_days,
            created_at__lt=last_30_days
        ).count()

        performance_change = 0
        if previous_reports > 0:
            performance_change = round(((recent_reports - previous_reports) / previous_reports) * 100, 1)

        # Prepare chart data for frontend
        chart_data = {
            'monthly_trends': {
                'labels': [datetime.strptime(month, '%Y-%m').strftime('%b %Y') for month, _ in sorted_months],
                'data': [count for _, count in sorted_months]
            },
            'activity_breakdown': {
                'labels': list(activity_stats.keys()),
                'data': list(activity_stats.values())
            },
            'weekday_distribution': {
                'labels': weekday_names,
                'data': [weekday_stats[i] for i in range(7)]
            }
        }

        context = {
            'title': 'Analytics & Insights',
            'business': business,
            'date_range': {
                'start': start_date.strftime('%Y-%m-%d'),
                'end': end_date.strftime('%Y-%m-%d'),
            },
            'stats': {
                'total_reports': total_reports,
                'avg_reports_per_month': avg_reports_per_month,
                'most_active_day': most_active_day_name,
                'recent_reports': recent_reports,
                'performance_change': performance_change,
            },
            'activity_stats': activity_stats,
            'chart_data': json.dumps(chart_data),
            'has_data': total_reports > 0,
        }

        return render(request, self.template_name, context)


@login_required
def edit_report(request, report_id):
    """View for editing an existing report"""
    report = get_object_or_404(ProductionData, id=report_id, business=request.user)

    if request.method == 'POST':
        form = ProductionDataForm(request.POST, request.FILES, instance=report, business=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Report updated successfully!")
            return redirect('GBVC_database:previous_reports')
    else:
        form = ProductionDataForm(instance=report, business=request.user)

    context = {
        'form': form,
        'report': report,
        'title': f'Edit Report - {report.created_at.strftime("%Y-%m-%d")}',
        'business': request.user,
        'is_edit': True,
    }

    return render(request, 'production/edit_report.html', context)


@login_required
def report_detail(request, report_id):
    """View for displaying detailed report information"""
    report = get_object_or_404(
        ProductionData.objects.select_related('business').prefetch_related('activities'),
        id=report_id,
        business=request.user
    )

    context = {
        'report': report,
        'title': f'Report Details - {report.created_at.strftime("%Y-%m-%d")}',
        'business': request.user,
    }

    return render(request, 'production/report_detail.html', context)


class ProductionDataListView(LoginRequiredMixin, ListView):
    model = ProductionData
    template_name = 'production/production_data_list.html'
    context_object_name = 'production_data_list'
    paginate_by = 20

    def get_queryset(self):
        # FIXED: Filter by logged-in business user first
        queryset = ProductionData.objects.filter(
            business=self.request.user
        ).select_related('business').order_by('-created_at')

        # Search functionality
        search_query = self.request.GET.get('search', '')
        if search_query:
            queryset = queryset.filter(
                Q(email__icontains=search_query) |
                Q(other_activity__icontains=search_query) |
                Q(activities__icontains=search_query) |
                Q(impact_story__icontains=search_query) |
                Q(other_comments__icontains=search_query)
            )

        # Date range filter
        date_from = self.request.GET.get('date_from', '')
        date_to = self.request.GET.get('date_to', '')

        if date_from:
            try:
                date_from_parsed = datetime.strptime(date_from, '%Y-%m-%d').date()
                queryset = queryset.filter(activity_date__gte=date_from_parsed)
            except ValueError:
                pass

        if date_to:
            try:
                date_to_parsed = datetime.strptime(date_to, '%Y-%m-%d').date()
                queryset = queryset.filter(activity_date__lte=date_to_parsed)
            except ValueError:
                pass

        # Quick date filters
        date_range = self.request.GET.get('date_range', '')
        if date_range:
            today = timezone.now().date()
            if date_range == 'today':
                queryset = queryset.filter(activity_date=today)
            elif date_range == 'week':
                week_ago = today - timedelta(days=7)
                queryset = queryset.filter(activity_date__gte=week_ago)
            elif date_range == 'month':
                month_ago = today - timedelta(days=30)
                queryset = queryset.filter(activity_date__gte=month_ago)
            elif date_range == 'quarter':
                quarter_ago = today - timedelta(days=90)
                queryset = queryset.filter(activity_date__gte=quarter_ago)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # REMOVED: context['businesses'] - not needed for client view

        # Add current filter values to maintain state
        context['current_search'] = self.request.GET.get('search', '')
        context['current_date_from'] = self.request.GET.get('date_from', '')
        context['current_date_to'] = self.request.GET.get('date_to', '')
        context['current_date_range'] = self.request.GET.get('date_range', '')

        # Add summary statistics (only for this business)
        queryset = self.get_queryset()
        context['total_records'] = queryset.count()
        context['business'] = self.request.user

        return context



class ProductionDataSuccessView(LoginRequiredMixin, TemplateView):
    """Success page after completing production data form"""
    template_name = 'production/production_data_success.html'
    login_url = '/login/'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['business'] = self.request.user
        return context


class ProductionDataDetailView(LoginRequiredMixin, DetailView):
    """Detail view for individual production data report"""
    model = ProductionData
    template_name = 'production/production_data_detail.html'
    context_object_name = 'production_data'
    login_url = '/login/'

    def get_object(self, queryset=None):
        """Ensure user can only view their own production data"""
        obj = get_object_or_404(
            ProductionData,
            pk=self.kwargs['pk'],
            business=self.request.user
        )
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['business'] = self.request.user
        return context


class ProductionDataEditView(LoginRequiredMixin, DetailView):
    """Edit view for production data - redirects to form with pre-filled data"""
    model = ProductionData
    login_url = '/login/'

    def get_object(self, queryset=None):
        """Ensure user can only edit their own production data"""
        obj = get_object_or_404(
            ProductionData,
            pk=self.kwargs['pk'],
            business=self.request.user
        )
        return obj

    def get(self, request, *args, **kwargs):
        """Redirect to main form with edit context"""
        production_data = self.get_object()

        # Clear any existing session data
        session_keys_to_clear = [
            'production_data_id', 'completed_steps', 'impact_story',
            'other_comments', 'interlude_responses'
        ]
        for key in session_keys_to_clear:
            request.session.pop(key, None)

        # Set up session for editing
        request.session['production_data_id'] = production_data.id
        request.session['completed_steps'] = []
        request.session['impact_story'] = production_data.impact_story or ''
        request.session['other_comments'] = production_data.other_comments or ''
        request.session['interlude_responses'] = {}
        request.session['edit_mode'] = True

        messages.info(request, f"Editing report #{production_data.id}")
        return redirect('GBVC_database:production_data_form')


class ProductionDataDeleteView(LoginRequiredMixin, DeleteView):
    """Delete view for production data reports"""
    model = ProductionData
    success_url = reverse_lazy('GBVC_database:production_data_list')
    login_url = '/login/'

    def get_object(self, queryset=None):
        """Ensure user can only delete their own production data"""
        obj = get_object_or_404(
            ProductionData,
            pk=self.kwargs['pk'],
            business=self.request.user
        )
        return obj

    def delete(self, request, *args, **kwargs):
        """Handle the deletion with success message"""
        self.object = self.get_object()
        report_id = self.object.id
        success_url = self.get_success_url()

        # Delete the object
        self.object.delete()

        # Add success message
        messages.success(
            request,
            f"Production data report #{report_id} has been successfully deleted."
        )

        return redirect(success_url)

    def get(self, request, *args, **kwargs):
        """Handle GET requests (direct delete confirmation)"""
        # For security, we'll redirect GET requests to the list view
        # The delete should only happen via POST from the modal
        messages.warning(request, "Please use the delete button on the report card to delete reports.")
        return redirect('GBVC_database:production_data_list')




@login_required
def analytics_dashboard(request):
    """Main analytics dashboard view"""

    user_business = request.user  # Business user
    is_hq = request.user.is_staff or request.user.is_superuser

    if is_hq:
        queryset = ProductionData.objects.all()
    else:
        queryset = ProductionData.objects.filter(business=user_business)

    # Get date range from request
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)  # Default last 30 days

    if request.GET.get('start_date'):
        start_date = datetime.strptime(request.GET['start_date'], '%Y-%m-%d').date()
    if request.GET.get('end_date'):
        end_date = datetime.strptime(request.GET['end_date'], '%Y-%m-%d').date()

    # Filter queryset by date range
    queryset = queryset.filter(activity_date__range=(start_date, end_date))
    context = {
        'is_hq': is_hq,
        'user_business': user_business,
        'start_date': start_date,
        'end_date': end_date,
        'section': request.GET.get('section', 'overview')
    }

    return render(request, 'analytics/analytics.html', context)


@login_required
def analytics_api_overview(request):
    """API endpoint for overview analytics data"""
    try:
        user_business = request.user
        is_hq = request.user.is_staff or request.user.is_superuser

        # Get date parameters - make them optional
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')

        # Base filter - start with no date filter to show all data
        production_filter = Q()

        # Only add date filter if dates are provided
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                production_filter &= Q(activity_date__range=[start_date, end_date])
            except ValueError:
                return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

        # Apply business filter if user is not HQ
        if not is_hq and user_business:
            production_filter &= Q(business=user_business)

        production_data = ProductionData.objects.filter(production_filter)

        # Calculate overview KPIs
        total_production_kg = 0
        total_revenue = 0
        total_hectares = 0

        # Charcoal data
        charcoal_production = models.CharcoalProduction.objects.filter(
            production_data__in=production_data
        ).aggregate(
            total_kg=Sum('produced_kg'),
            stock_kg=Sum('stock_kg')
        )
        charcoal_sales = models.CharcoalSales.objects.filter(
            production_data__in=production_data
        ).aggregate(
            total_revenue=Sum('revenue')
        )

        total_production_kg += charcoal_production['total_kg'] or 0
        total_revenue += charcoal_sales['total_revenue'] or 0

        crop_farming = CropFarming.objects.filter(
            production_data__in=production_data
        ).aggregate(
            total_hectares=Sum('area_worked_hectares')
        )

        crop_sales = CropSale.objects.filter(
            crop_farming__production_data__in=production_data
        ).aggregate(
            total_revenue=Sum('revenue_rands'),
            total_kg=Sum('quantity_kg')
        )

        total_hectares += crop_farming['total_hectares'] or 0
        total_revenue += crop_sales['total_revenue'] or 0
        total_production_kg += crop_sales['total_kg'] or 0

        firewood_production = models.FirewoodProduction.objects.filter(
            production_data__in=production_data
        ).aggregate(total_kg=Sum('produced_kg'))

        firewood_sales = models.FirewoodSales.objects.filter(
            production_data__in=production_data
        ).aggregate(total_revenue=Sum('revenue'))

        total_production_kg += firewood_production['total_kg'] or 0
        total_revenue += firewood_sales['total_revenue'] or 0

        # Land restoration data
        land_restoration = models.LandRestoration.objects.filter(
            production_data__in=production_data
        ).aggregate(total_hectares=Sum('hectares_restored'))

        total_hectares += land_restoration['total_hectares'] or 0

        # Bush clearing data
        bush_clearing = models.BushClearing.objects.filter(
            production_data__in=production_data
        ).aggregate(total_hectares=Sum('hectares'))

        total_hectares += bush_clearing['total_hectares'] or 0

        # Activity distribution
        activity_counts = {}
        for prod in production_data:
            for activity in prod.activities:
                activity_counts[activity] = activity_counts.get(activity, 0) + 1

        # Production trends (last 7 days from end_date or today)
        if start_date_str and end_date_str:
            trend_end_date = end_date
        else:
            trend_end_date = datetime.now().date()

        trend_dates = []
        charcoal_trend = []
        firewood_trend = []
        crops_trend = []

        for i in range(7):
            date = trend_end_date - timedelta(days=6-i)
            trend_dates.append(date.strftime('%Y-%m-%d'))

            daily_filter = Q(activity_date=date)
            if not is_hq and user_business:
                daily_filter &= Q(business=user_business)

            daily_production = ProductionData.objects.filter(daily_filter)

            # Daily charcoal
            daily_charcoal = models.CharcoalProduction.objects.filter(
                production_data__in=daily_production
            ).aggregate(Sum('produced_kg'))['produced_kg__sum'] or 0
            charcoal_trend.append(float(daily_charcoal))

            # Daily firewood
            daily_firewood = models.FirewoodProduction.objects.filter(
                production_data__in=daily_production
            ).aggregate(Sum('produced_kg'))['produced_kg__sum'] or 0
            firewood_trend.append(float(daily_firewood))

            # Daily crops
            daily_crops = CropSale.objects.filter(
                crop_farming__production_data__in=daily_production
            ).aggregate(Sum('quantity_kg'))['quantity_kg__sum'] or 0
            crops_trend.append(float(daily_crops))

        # Revenue by province
        if is_hq:
            province_revenues = {}
            businesses = Business.objects.all()
            for business in businesses:
                province = business.get_province_display()
                if province not in province_revenues:
                    province_revenues[province] = 0

                # Get business revenue within the filtered data
                business_production = production_data.filter(business=business)

                business_charcoal_revenue = models.CharcoalSales.objects.filter(
                    production_data__in=business_production
                ).aggregate(Sum('revenue'))['revenue__sum'] or 0

                business_crop_revenue = CropSale.objects.filter(
                    crop_farming__production_data__in=business_production
                ).aggregate(Sum('revenue_rands'))['revenue_rands__sum'] or 0

                business_firewood_revenue = models.FirewoodSales.objects.filter(
                    production_data__in=business_production
                ).aggregate(Sum('revenue'))['revenue__sum'] or 0

                province_revenues[province] += (
                    business_charcoal_revenue + business_crop_revenue + business_firewood_revenue
                )
        else:
            province_revenues = {user_business.get_province_display(): total_revenue}

        # Business performance
        business_performance = []
        if is_hq:
            for business in Business.objects.all():
                business_production = production_data.filter(business=business)

                business_revenue = 0
                # Calculate total business revenue
                business_charcoal = models.CharcoalSales.objects.filter(
                    production_data__in=business_production
                ).aggregate(Sum('revenue'))['revenue__sum'] or 0

                business_crops = CropSale.objects.filter(
                    crop_farming__production_data__in=business_production
                ).aggregate(Sum('revenue_rands'))['revenue_rands__sum'] or 0

                business_firewood = models.FirewoodSales.objects.filter(
                    production_data__in=business_production
                ).aggregate(Sum('revenue'))['revenue__sum'] or 0

                business_revenue = business_charcoal + business_crops + business_firewood

                if business_revenue > 0:  # Only include businesses with revenue in the period
                    business_performance.append({
                        'business': business.name,
                        'revenue': float(business_revenue)
                    })

        # Active businesses count
        active_businesses = production_data.values('business').distinct().count()

        data = {
            'kpis': {
                'total_production_kg': f"{total_production_kg:,.0f}",
                'total_revenue': f"{total_revenue:,.2f}",
                'total_hectares': f"{total_hectares:,.1f}",
                'active_businesses': active_businesses
            },
            'production_trends': {
                'dates': trend_dates,
                'charcoal': charcoal_trend,
                'firewood': firewood_trend,
                'crops': crops_trend
            },
            'activity_distribution': {
                'labels': list(activity_counts.keys()),
                'counts': list(activity_counts.values())
            },
            'revenue_by_province': {
                'provinces': list(province_revenues.keys()),
                'revenues': [float(v) for v in province_revenues.values()]
            },
            'business_performance': {
                'businesses': [bp['business'] for bp in business_performance],
                'revenues': [bp['revenue'] for bp in business_performance]
            }
        }

        return JsonResponse(data)

    except Exception as e:
        return JsonResponse({'error': f'Server error: {str(e)}'}, status=500)



@login_required
def analytics_api_crop_farming(request):
    """API endpoint for crop farming analytics"""
    try:
        # === USER CONTEXT HANDLING ===
        # Handle both Business users and Django admin users
        is_hq = request.user.is_staff or request.user.is_superuser

        # Only use user_business if they're NOT an admin
        if is_hq:
            user_business = None
        else:
            # Check if this is a Business model user (has 'name' attribute)
            user_business = request.user if hasattr(request.user, 'name') else None

        # === DATE PARAMETERS ===
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')

        # === BUILD FILTER ===
        crop_farming_filter = Q()

        # Add date filter if provided
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                crop_farming_filter &= Q(date__range=[start_date, end_date])
            except ValueError:
                return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

        # Add business filter only if NOT HQ
        if not is_hq and user_business:
            crop_farming_filter &= Q(production_data__business=user_business)

        # Filter out records with critical NULL values
        crop_farming_filter &= Q(
            production_data__isnull=False,  # Must have production_data link
        )

        # === QUERY DATA ===
        crop_farming = CropFarming.objects.filter(crop_farming_filter)

        # === CALCULATE KPIs WITH NULL SAFETY ===
        # === CALCULATE KPIs WITH NULL SAFETY ===
        total_hectares = crop_farming.aggregate(
            Sum('area_worked_hectares')
        )['area_worked_hectares__sum'] or 0

        kpis = {
            'total_hectares_worked': total_hectares,
            'unique_crops_grown': crop_farming.values('which_crop').distinct().count(),
            # FIX: ManyToMany fields need to check if they have any relations
            'farms_with_pest_issues': crop_farming.annotate(
                pest_count=Count('pests_identified')
            ).filter(pest_count__gt=0).count(),
            'farms_with_disease_issues': crop_farming.filter(
                diseases_observed=True
            ).count(),
        }

        # === CALCULATE TOTALS WITH NULL SAFETY ===
        total_harvested_kg = 0
        total_sold_kg = 0
        total_revenue = 0

        for cf in crop_farming:
            # Use @property methods with null safety
            try:
                if cf.total_harvested_kg is not None:
                    total_harvested_kg += cf.total_harvested_kg
            except (AttributeError, TypeError):
                pass

            try:
                if cf.total_sold_kg is not None:
                    total_sold_kg += cf.total_sold_kg
            except (AttributeError, TypeError):
                pass

            try:
                if cf.total_revenue is not None:
                    total_revenue += cf.total_revenue
            except (AttributeError, TypeError):
                pass

        # Format KPIs
        kpis['total_harvested_kg'] = f"{total_harvested_kg:,.0f}"
        kpis['total_sold_kg'] = f"{total_sold_kg:,.0f}"
        kpis['total_revenue'] = f"{total_revenue:,.2f}"

        # Calculate yield per hectare with safe division
        if kpis['total_hectares_worked'] > 0:
            yield_per_hectare = total_harvested_kg / kpis['total_hectares_worked']
            kpis['avg_yield_kg_per_hectare'] = f"{yield_per_hectare:.1f}"
        else:
            kpis['avg_yield_kg_per_hectare'] = "0.0"

        # Format hectares
        kpis['total_hectares_worked'] = f"{total_hectares:,.1f}"

        # === HARVEST VS SALES BY CROP TYPE ===
        crop_data = {}

        for cf in crop_farming.prefetch_related('harvests', 'sales', 'which_crop'):
            # Check if which_crop exists and is not None
            if not cf.which_crop or not cf.which_crop.exists():
                continue

            try:
                for crop in cf.which_crop.all():
                    # Get crop name safely
                    crop_name = getattr(crop, 'crop_type', None) or 'Unknown'

                    if crop_name not in crop_data:
                        crop_data[crop_name] = {'harvested': 0, 'sold': 0}

                    # Get harvest for this crop - NULL SAFE
                    try:
                        if hasattr(cf, 'harvests') and cf.harvests.exists():
                            harvest = cf.harvests.filter(crop=crop).first()
                            if harvest and harvest.quantity_kg:
                                crop_data[crop_name]['harvested'] += float(harvest.quantity_kg)
                    except (AttributeError, TypeError, ValueError):
                        pass

                    # Get sales for this crop - NULL SAFE
                    try:
                        if hasattr(cf, 'sales') and cf.sales.exists():
                            for sale in cf.sales.filter(crop=crop):
                                if sale and sale.quantity_kg:
                                    crop_data[crop_name]['sold'] += float(sale.quantity_kg)
                    except (AttributeError, TypeError, ValueError):
                        pass

            except (AttributeError, TypeError) as e:
                # Skip this crop farming record if there's an issue
                continue

        # === INPUT USAGE DISTRIBUTION ===
        input_usage = {}

        for cf in crop_farming.prefetch_related('inputs_applied'):
            try:
                if hasattr(cf, 'inputs_applied') and cf.inputs_applied.exists():
                    for input_item in cf.inputs_applied.all():
                        input_name = getattr(input_item, 'name', 'Unknown')
                        if input_name:
                            input_usage[input_name] = input_usage.get(input_name, 0) + 1
            except (AttributeError, TypeError):
                continue

        # === PEST AND DISEASE TRENDS ===
        try:
            pest_disease_data = crop_farming.annotate(
                month=TruncMonth('date')
            ).values('month').annotate(
                pest_count=Count('pests_identified'),
                disease_count=Count('diseases_identified', filter=Q(diseases_observed=True))
            ).order_by('month')

            # Format pest/disease data safely
            pest_disease_months = []
            pest_counts = []
            disease_counts = []

            for pd in pest_disease_data:
                if pd.get('month'):
                    pest_disease_months.append(pd['month'].strftime('%b %Y'))
                    pest_counts.append(pd.get('pest_count', 0))
                    disease_counts.append(pd.get('disease_count', 0))

        except Exception as e:
            pest_disease_months = []
            pest_counts = []
            disease_counts = []

        # === YIELD TRENDS OVER TIME ===
        yield_trends = []
        yield_dates = []

        for cf in crop_farming.order_by('date'):
            try:
                # Check for valid area and harvest data
                if (cf.area_worked_hectares and
                    cf.area_worked_hectares > 0 and
                    cf.total_harvested_kg is not None):

                    daily_yield = cf.total_harvested_kg / float(cf.area_worked_hectares)

                    # Skip invalid yields (NaN, Inf, negative)
                    if daily_yield >= 0 and daily_yield < 1e10:  # Reasonable upper limit
                        yield_trends.append(float(daily_yield))
                        yield_dates.append(cf.date.strftime('%Y-%m-%d'))

            except (AttributeError, TypeError, ValueError, ZeroDivisionError):
                continue

        # === BUILD RESPONSE ===
        data = {
            'kpis': kpis,
            'harvest_vs_sales': {
                'crop_types': list(crop_data.keys()) if crop_data else [],
                'harvested': [crop_data[crop]['harvested'] for crop in crop_data.keys()] if crop_data else [],
                'sold': [crop_data[crop]['sold'] for crop in crop_data.keys()] if crop_data else []
            },
            'input_usage': {
                'input_types': list(input_usage.keys()) if input_usage else [],
                'usage_counts': list(input_usage.values()) if input_usage else []
            },
            'pest_disease_incidents': {
                'months': pest_disease_months,
                'pest_counts': pest_counts,
                'disease_counts': disease_counts
            },
            'yield_trends': {
                'dates': yield_dates,
                'yield_per_hectare': yield_trends
            }
        }

        return JsonResponse(data)

    except Exception as e:
        # Log full error to console for debugging
        print(f"=== ERROR in analytics_api_crop_farming ===")
        print(f"Error: {str(e)}")
        traceback.print_exc(file=sys.stdout)
        print(f"=== END ERROR ===")

        return JsonResponse({
            'error': f'Server error: {str(e)}',
            'details': 'Check server logs for full traceback'
        }, status=500)



@login_required
def analytics_api_charcoal(request):
    """API endpoint for charcoal analytics"""
    try:
        user_business = request.user if hasattr(request.user, 'name') else None
        is_hq = request.user.is_staff or request.user.is_superuser

        # Get date parameters - make them optional
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')

        # Base filter - start with no date filter
        production_filter = Q()

        # Only add date filter if dates are provided
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                production_filter &= Q(production_data__activity_date__range=[start_date, end_date])
            except ValueError:
                return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

        if not is_hq and user_business:
            production_filter &= Q(production_data__business=user_business)

        charcoal_production = models.CharcoalProduction.objects.filter(production_filter)
        charcoal_sales = models.CharcoalSales.objects.filter(production_filter)

        # Calculate KPIs
        kpis = {
            'total_produced_kg': charcoal_production.aggregate(
                Sum('produced_kg'))['produced_kg__sum'] or 0,
            'total_sold_kg': charcoal_sales.aggregate(
                Sum('quantity_kg'))['quantity_kg__sum'] or 0,
            'total_revenue': charcoal_sales.aggregate(
                Sum('revenue'))['revenue__sum'] or 0,
            'total_kilns_burned': charcoal_production.aggregate(
                Sum('kilns_burned'))['kilns_burned__sum'] or 0,
            'avg_stock_kg': charcoal_production.aggregate(
                Avg('stock_kg'))['stock_kg__avg'] or 0,
        }

        # Format KPIs
        for key, value in kpis.items():
            if 'total' in key or 'avg' in key:
                kpis[key] = f"{float(value):,.0f}"

        # Daily production trend
        daily_production = {}
        for prod in charcoal_production.select_related('production_data'):
            date = prod.production_data.activity_date.strftime('%Y-%m-%d')
            daily_production[date] = daily_production.get(date, 0) + float(prod.produced_kg or 0)

        # Production vs Sales comparison
        prod_vs_sales = {}
        for prod in charcoal_production.select_related('production_data'):
            date = prod.production_data.activity_date.strftime('%Y-%m-%d')
            prod_vs_sales[date] = prod_vs_sales.get(date, {'production': 0, 'sales': 0})
            prod_vs_sales[date]['production'] += float(prod.produced_kg or 0)

        for sale in charcoal_sales.select_related('production_data'):
            date = sale.production_data.activity_date.strftime('%Y-%m-%d')
            if date not in prod_vs_sales:
                prod_vs_sales[date] = {'production': 0, 'sales': 0}
            prod_vs_sales[date]['sales'] += float(sale.quantity_kg or 0)

        # Kiln efficiency analysis
        kiln_efficiency = {}
        for prod in charcoal_production:
            if prod.kilns_burned > 0 and prod.produced_kg:
                efficiency = float(prod.produced_kg) / prod.kilns_burned
                kiln_num = f"Kiln {prod.id % 10 + 1}"  # Simulate kiln numbers
                kiln_efficiency[kiln_num] = kiln_efficiency.get(kiln_num, [])
                kiln_efficiency[kiln_num].append(efficiency)

        # Average efficiency per kiln
        kiln_avg_efficiency = {}
        for kiln, efficiencies in kiln_efficiency.items():
            kiln_avg_efficiency[kiln] = sum(efficiencies) / len(efficiencies)

        data = {
            'kpis': kpis,
            'daily_production': {
                'dates': sorted(daily_production.keys()),
                'daily_production': [daily_production[date] for date in sorted(daily_production.keys())]
            },
            'production_vs_sales': {
                'dates': sorted(prod_vs_sales.keys()),
                'production': [prod_vs_sales[date]['production'] for date in sorted(prod_vs_sales.keys())],
                'sales': [prod_vs_sales[date]['sales'] for date in sorted(prod_vs_sales.keys())]
            },
            'kiln_efficiency': {
                'kiln_numbers': list(kiln_avg_efficiency.keys()),
                'efficiency_rates': [round(eff, 1) for eff in kiln_avg_efficiency.values()]
            }
        }

        return JsonResponse(data)

    except Exception as e:
        return JsonResponse({'error': f'Server error: {str(e)}'}, status=500)



@login_required
@login_required
def analytics_api_firewood(request):
    """API endpoint for firewood analytics"""
    try:
        user_business = request.user if hasattr(request.user, 'name') else None
        is_hq = request.user.is_staff or request.user.is_superuser

        # Get date parameters - make them optional
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')

        # Base filter - start with no date filter
        production_filter = Q()

        # Only add date filter if dates are provided
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                production_filter &= Q(production_data__activity_date__range=[start_date, end_date])
            except ValueError:
                return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

        if not is_hq and user_business:
            production_filter &= Q(production_data__business=user_business)

        firewood_production = models.FirewoodProduction.objects.filter(production_filter)
        firewood_sales = models.FirewoodSales.objects.filter(production_filter)

        # Calculate KPIs
        kpis = {
            'total_produced_kg': firewood_production.aggregate(
                Sum('produced_kg'))['produced_kg__sum'] or 0,
            'total_sold_kg': firewood_sales.aggregate(
                Sum('quantity_kg'))['quantity_kg__sum'] or 0,
            'total_revenue': firewood_sales.aggregate(
                Sum('revenue'))['revenue__sum'] or 0,
            'avg_stock_kg': firewood_production.aggregate(
                Avg('stock_kg'))['stock_kg__avg'] or 0,
        }

        # Format KPIs
        for key, value in kpis.items():
            kpis[key] = f"{float(value):,.0f}"

        # Production and sales trends
        production_trend = {}
        sales_trend = {}

        for prod in firewood_production.select_related('production_data'):
            date = prod.production_data.activity_date.strftime('%Y-%m-%d')
            production_trend[date] = production_trend.get(date, 0) + float(prod.produced_kg or 0)

        for sale in firewood_sales.select_related('production_data'):
            date = sale.production_data.activity_date.strftime('%Y-%m-%d')
            sales_trend[date] = sales_trend.get(date, 0) + float(sale.quantity_kg or 0)

        # Combine dates
        all_dates = sorted(set(list(production_trend.keys()) + list(sales_trend.keys())))

        data = {
            'kpis': kpis,
            'production_sales_trend': {
                'dates': all_dates,
                'production': [production_trend.get(date, 0) for date in all_dates],
                'sales': [sales_trend.get(date, 0) for date in all_dates]
            }
        }

        return JsonResponse(data)

    except Exception as e:
        return JsonResponse({'error': f'Server error: {str(e)}'}, status=500)


@login_required
def analytics_api_land_restoration(request):
    """API endpoint for land restoration analytics"""
    try:
        user_business = request.user if hasattr(request.user, 'name') else None
        is_hq = request.user.is_staff or request.user.is_superuser

        # Get date parameters - make them optional
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')

        # Base filter - start with no date filter
        restoration_filter = Q()

        # Only add date filter if dates are provided
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                restoration_filter &= Q(production_data__activity_date__range=[start_date, end_date])
            except ValueError:
                return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

        if not is_hq and user_business:
            restoration_filter &= Q(production_data__business=user_business)

        land_restoration = models.LandRestoration.objects.filter(restoration_filter)

        # Calculate KPIs
        kpis = {
            'total_hectares_restored': land_restoration.aggregate(
                Sum('hectares_restored'))['hectares_restored__sum'] or 0,
            'erosion_controls_implemented': land_restoration.filter(
                erosion_control_implemented=True).count(),
            'wildlife_sightings_count': land_restoration.exclude(
                wildlife_sightings__isnull=True).exclude(wildlife_sightings='').count(),
            'soil_improvement_percentage': 85,  # This would need to be calculated based on observations
        }

        # Format numeric KPIs
        kpis['total_hectares_restored'] = f"{float(kpis['total_hectares_restored']):,.1f}"

        # Monthly restoration progress
        monthly_progress = land_restoration.annotate(
            month=TruncMonth('production_data__activity_date')
        ).values('month').annotate(
            total_hectares=Sum('hectares_restored')
        ).order_by('month')

        # Erosion control methods distribution
        erosion_methods = {}
        for restoration in land_restoration:
            if restoration.erosion_control_implemented and restoration.erosion_control_methods:
                methods = restoration.erosion_control_methods.split(',')
                for method in methods:
                    method = method.strip()
                    erosion_methods[method] = erosion_methods.get(method, 0) + 1

        data = {
            'kpis': kpis,
            'monthly_progress': {
                'months': [mp['month'].strftime('%b %Y') for mp in monthly_progress],
                'hectares_restored': [float(mp['total_hectares'] or 0) for mp in monthly_progress]
            },
            'erosion_methods': {
                'methods': list(erosion_methods.keys()),
                'counts': list(erosion_methods.values())
            }
        }

        return JsonResponse(data)

    except Exception as e:
        return JsonResponse({'error': f'Server error: {str(e)}'}, status=500)


@login_required
def analytics_api_livestock(request):
    """API endpoint for livestock feed analytics"""
    try:
        user_business = request.user if hasattr(request.user, 'name') else None
        is_hq = request.user.is_staff or request.user.is_superuser

        # Get date parameters - make them optional
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')

        # Base filter - start with no date filter
        production_filter = Q()

        # Only add date filter if dates are provided
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                production_filter &= Q(production_data__activity_date__range=[start_date, end_date])
            except ValueError:
                return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

        if not is_hq and user_business:
            production_filter &= Q(production_data__business=user_business)

        livestock_production = models.AnimalFeedProduction.objects.filter(production_filter)
        livestock_sales = models.AnimalFeedSales.objects.filter(production_filter)

        # Calculate KPIs
        kpis = {
            'total_produced_kg': livestock_production.aggregate(
                Sum('produced_kg'))['produced_kg__sum'] or 0,
            'total_sold_kg': livestock_sales.aggregate(
                Sum('quantity_kg'))['quantity_kg__sum'] or 0,
            'total_revenue': livestock_sales.aggregate(
                Sum('revenue'))['revenue__sum'] or 0,
            'avg_stock_kg': livestock_production.aggregate(
                Avg('stock_kg'))['stock_kg__avg'] or 0,
        }

        # Format KPIs
        for key, value in kpis.items():
            kpis[key] = f"{float(value):,.0f}"

        # Production and stock levels over time
        production_data = {}
        stock_data = {}

        for prod in livestock_production.select_related('production_data'):
            date = prod.production_data.activity_date.strftime('%Y-%m-%d')
            production_data[date] = production_data.get(date, 0) + float(prod.produced_kg or 0)
            stock_data[date] = float(prod.stock_kg or 0)  # Latest stock level for that date

        all_dates = sorted(production_data.keys())

        data = {
            'kpis': kpis,
            'production_stock_levels': {
                'dates': all_dates,
                'production': [production_data.get(date, 0) for date in all_dates],
                'stock_levels': [stock_data.get(date, 0) for date in all_dates]
            }
        }

        return JsonResponse(data)

    except Exception as e:
        return JsonResponse({'error': f'Server error: {str(e)}'}, status=500)


@login_required
def analytics_api_bush_clearing(request):
    """API endpoint for bush clearing analytics"""
    try:
        # === USER CONTEXT HANDLING ===
        is_hq = request.user.is_staff or request.user.is_superuser

        if is_hq:
            user_business = None
        else:
            user_business = request.user if hasattr(request.user, 'name') else None

        # === DATE PARAMETERS ===
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')

        # === BUILD FILTER ===
        clearing_filter = Q()

        # Add date filter if provided
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                clearing_filter &= Q(production_data__activity_date__range=[start_date, end_date])
            except ValueError:
                return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

        # Add business filter only if NOT HQ
        if not is_hq and user_business:
            clearing_filter &= Q(production_data__business=user_business)

        # Ensure production_data exists
        clearing_filter &= Q(production_data__isnull=False)

        # === QUERY DATA ===
        bush_clearing = models.BushClearing.objects.filter(clearing_filter)

        # === CALCULATE KPIs WITH NULL SAFETY ===
        total_hectares = bush_clearing.aggregate(
            Sum('hectares')
        )['hectares__sum'] or 0

        kpis = {
            'total_hectares_cleared': f"{float(total_hectares):,.1f}"
        }

        # === MONTHLY CLEARING PROGRESS ===
        try:
            monthly_progress = bush_clearing.annotate(
                month=TruncMonth('production_data__activity_date')
            ).values('month').annotate(
                total_hectares=Sum('hectares')
            ).order_by('month')

            # Format safely
            months = []
            hectares_cleared = []

            for mp in monthly_progress:
                if mp.get('month'):
                    try:
                        months.append(mp['month'].strftime('%b %Y'))
                        hectares_cleared.append(float(mp.get('total_hectares') or 0))
                    except (AttributeError, ValueError):
                        continue

        except Exception as e:
            print(f"Error in monthly_progress: {str(e)}")
            months = []
            hectares_cleared = []

        # === CLEARING METHODS DISTRIBUTION ===
        method_distribution = {}

        for clearing in bush_clearing.select_related('production_data'):
            try:
                # Safe access to clearing_method
                method = getattr(clearing, 'clearing_method', None)
                if not method:
                    method = 'Unknown'
                method_distribution[method] = method_distribution.get(method, 0) + 1
            except (AttributeError, TypeError):
                method_distribution['Unknown'] = method_distribution.get('Unknown', 0) + 1

        # === BUILD RESPONSE ===
        data = {
            'kpis': kpis,
            'monthly_progress': {
                'months': months,
                'hectares_cleared': hectares_cleared
            },
            'clearing_methods': {
                'methods': list(method_distribution.keys()) if method_distribution else [],
                'counts': list(method_distribution.values()) if method_distribution else []
            }
        }

        return JsonResponse(data)

    except Exception as e:
        # Log full error to console
        print(f"=== ERROR in analytics_api_bush_clearing ===")
        print(f"Error: {str(e)}")
        traceback.print_exc(file=sys.stdout)
        print(f"=== END ERROR ===")

        return JsonResponse({
            'error': f'Server error: {str(e)}',
            'details': 'Check server logs for full traceback'
        }, status=500)


@login_required
def analytics_api_briquette(request):
    """API endpoint for briquette analytics"""
    try:
        # === USER CONTEXT HANDLING ===
        is_hq = request.user.is_staff or request.user.is_superuser

        if is_hq:
            user_business = None
        else:
            user_business = request.user if hasattr(request.user, 'name') else None

        # === DATE PARAMETERS ===
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')

        # === BUILD FILTER ===
        production_filter = Q()

        # Add date filter if provided
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                production_filter &= Q(production_data__activity_date__range=[start_date, end_date])
            except ValueError:
                return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

        # Add business filter only if NOT HQ
        if not is_hq and user_business:
            production_filter &= Q(production_data__business=user_business)

        # Ensure production_data exists
        production_filter &= Q(production_data__isnull=False)

        # === QUERY DATA ===
        briquette_production = models.BriquetteProduction.objects.filter(production_filter)
        briquette_sales = models.BriquetteSales.objects.filter(production_filter)

        # === CALCULATE KPIs WITH NULL SAFETY ===
        total_produced = briquette_production.aggregate(
            Sum('produced_kg')
        )['produced_kg__sum'] or 0

        total_sold = briquette_sales.aggregate(
            Sum('quantity_kg')
        )['quantity_kg__sum'] or 0

        total_revenue = briquette_sales.aggregate(
            Sum('revenue')
        )['revenue__sum'] or 0

        # Calculate banana poles if available
        total_banana_poles = briquette_production.aggregate(
            Sum('banana_poles_kg')
        )['banana_poles_kg__sum'] or 0

        kpis = {
            'total_produced_kg': f"{float(total_produced):,.0f}",
            'total_banana_poles_kg': f"{float(total_banana_poles):,.0f}",
            'total_sold_kg': f"{float(total_sold):,.0f}",
            'total_revenue': f"{float(total_revenue):,.0f}",
        }

        # === PRODUCTION TRENDS ===
        production_trend = {}

        for prod in briquette_production.select_related('production_data'):
            try:
                # Safe access to production_data and activity_date
                if prod.production_data and hasattr(prod.production_data, 'activity_date'):
                    date = prod.production_data.activity_date.strftime('%Y-%m-%d')
                    produced_kg = float(prod.produced_kg) if prod.produced_kg else 0
                    production_trend[date] = production_trend.get(date, 0) + produced_kg
            except (AttributeError, ValueError, TypeError):
                continue

        # Sort dates and get corresponding production values
        all_dates = sorted(production_trend.keys())
        production_values = [production_trend.get(date, 0) for date in all_dates]

        # === BUILD RESPONSE ===
        data = {
            'kpis': kpis,
            'production_trend': {
                'dates': all_dates,
                'production': production_values
            }
        }

        return JsonResponse(data)

    except Exception as e:
        # Log full error to console
        print(f"=== ERROR in analytics_api_briquette ===")
        print(f"Error: {str(e)}")
        traceback.print_exc(file=sys.stdout)
        print(f"=== END ERROR ===")

        return JsonResponse({
            'error': f'Server error: {str(e)}',
            'details': 'Check server logs for full traceback'
        }, status=500)



@login_required
def analytics_api_biochar(request):
    """API endpoint for biochar analytics"""
    try:
        user_business = request.user if hasattr(request.user, 'name') else None
        is_hq = request.user.is_staff or request.user.is_superuser

        # Get date parameters - make them optional
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')

        # Base filter - start with no date filter
        production_filter = Q()

        # Only add date filter if dates are provided
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                production_filter &= Q(production_data__activity_date__range=[start_date, end_date])
            except ValueError:
                return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

        if not is_hq and user_business:
            production_filter &= Q(production_data__business=user_business)

        biochar_data = models.BiocharProduction.objects.filter(production_filter)  # Fixed model name
        biochar_sales = models.BiocharSales.objects.filter(production_filter)  # Fixed model name

        kpis = {
            "total_produced_kg": biochar_data.aggregate(
                Sum('produced_kg'))['produced_kg__sum'] or 0,
            "avg_quantity": biochar_sales.aggregate(  # Fixed typo from Ave to Avg
                Avg('quantity_kg'))['quantity_kg__avg'] or 0,
            "total_sold": biochar_sales.aggregate(
                Sum('quantity_kg'))['quantity_kg__sum'] or 0,
            'total_revenue': biochar_sales.aggregate(
                Sum('revenue'))['revenue__sum'] or 0,
        }

        for key, value in kpis.items():
            kpis[key] = f"{float(value):,.0f}"

        production_trend = {}

        for prod in biochar_data.select_related('production_data'):
            date = prod.production_data.activity_date.strftime('%Y-%m-%d')
            production_trend[date] = production_trend.get(date, 0) + float(prod.produced_kg or 0)

        all_dates = sorted(production_trend.keys())

        data = {
            'kpis': kpis,
            'production_trend': {
                'dates': all_dates,
                'production': [production_trend.get(date, 0) for date in all_dates]
            }
        }

        return JsonResponse(data)

    except Exception as e:
        return JsonResponse({'error': f'Server error: {str(e)}'}, status=500)


@login_required
def analytics_api_herbicide(request):
    """API endpoint for herbicide analytics"""
    try:
        user_business = request.user if hasattr(request.user, 'name') else None
        is_hq = request.user.is_staff or request.user.is_superuser

        # Get date parameters - make them optional
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')

        # Base filter - start with no date filter
        production_filter = Q()

        # Only add date filter if dates are provided
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                production_filter &= Q(production_data__activity_date__range=[start_date, end_date])
            except ValueError:
                return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

        if not is_hq and user_business:
            production_filter &= Q(production_data__business=user_business)

        # Get herbicide data
        herbicide_data = models.HerbicideApplication.objects.filter(
            production_filter
        ).select_related(
            'production_data',
            'production_data__business'
        ).order_by('production_data__activity_date')

        # Initialize aggregators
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

        # Herbicide type choices for display names
        herbicide_type_dict = dict(models.HerbicideApplication.HERBICIDE_TYPE_CHOICES)
        species_dict = dict(models.HerbicideApplication.INVASIVE_SPECIES_CHOICES)

        # Process each application
        for application in herbicide_data:
            # Area coverage
            if application.total_area_covered:
                total_area_covered += float(application.total_area_covered)
                daily_area_coverage[str(application.production_data.activity_date)] += float(application.total_area_covered)

            # Daily application counts
            daily_applications[str(application.production_data.activity_date)] += 1

            # Business application counts
            business_name = application.production_data.business.name if application.production_data.business else 'Unknown'
            business_applications[business_name] += 1

            # Process herbicide types and amounts
            if application.herbicide_types:
                for herbicide_type in application.herbicide_types:
                    herbicide_application_count_by_type[herbicide_type] += 1

                    # Add herbicide amounts if available
                    if application.herbicide_amounts and herbicide_type in application.herbicide_amounts:
                        amount = application.herbicide_amounts.get(herbicide_type, 0)
                        try:
                            amount_float = float(amount) if amount else 0
                            herbicide_usage_by_type[herbicide_type] += amount_float
                            total_herbicide_volume += amount_float
                        except (ValueError, TypeError):
                            pass  # Skip invalid amounts

            # Process invasive species targeted
            if application.invasive_species_targeted:
                for species in application.invasive_species_targeted:
                    invasive_species_targeted[species] += 1

            # Track issues
            if application.issues_experienced:
                issues_count += 1
                applications_with_issues.append({
                    'date': str(application.production_data.activity_date),
                    'business': business_name,
                    'details': application.issue_details or 'No details provided'
                })

        # Calculate derived KPIs
        avg_area_per_application = total_area_covered / total_applications if total_applications > 0 else 0
        avg_herbicide_per_hectare = total_herbicide_volume / total_area_covered if total_area_covered > 0 else 0
        issue_rate = (issues_count / total_applications * 100) if total_applications > 0 else 0

        # Format herbicide usage data with display names
        herbicide_usage_formatted = []
        for herbicide_type, total_amount in herbicide_usage_by_type.items():
            herbicide_usage_formatted.append({
                'type': herbicide_type,
                'display_name': herbicide_type_dict.get(herbicide_type, herbicide_type.replace('_', ' ').title()),
                'total_amount_litres': round(total_amount, 2),
                'application_count': herbicide_application_count_by_type[herbicide_type],
                'avg_amount_per_application': round(total_amount / herbicide_application_count_by_type[herbicide_type], 2)
                    if herbicide_application_count_by_type[herbicide_type] > 0 else 0
            })

        # Format invasive species data
        invasive_species_formatted = []
        for species, count in invasive_species_targeted.items():
            invasive_species_formatted.append({
                'species': species,
                'display_name': species_dict.get(species, species.replace('_', ' ').title()),
                'target_count': count,
                'percentage': round((count / total_applications * 100), 2) if total_applications > 0 else 0
            })

        # Sort data for better presentation
        herbicide_usage_formatted.sort(key=lambda x: x['total_amount_litres'], reverse=True)
        invasive_species_formatted.sort(key=lambda x: x['target_count'], reverse=True)

        # Prepare time series data
        daily_data = []
        for date_str in sorted(daily_applications.keys()):
            daily_data.append({
                'date': date_str,
                'applications': daily_applications[date_str],
                'area_covered': round(daily_area_coverage[date_str], 2)
            })

        # Prepare business breakdown
        business_data = [
            {'business': business, 'applications': count}
            for business, count in sorted(business_applications.items(), key=lambda x: x[1], reverse=True)
        ]

        # Compile response data
        response_data = {
            'summary': {
                'total_applications': total_applications,
                'total_area_covered_hectares': round(total_area_covered, 2),
                'total_herbicide_volume_litres': round(total_herbicide_volume, 2),
                'avg_area_per_application': round(avg_area_per_application, 2),
                'avg_herbicide_per_hectare': round(avg_herbicide_per_hectare, 2),
                'applications_with_issues': issues_count,
                'issue_rate_percentage': round(issue_rate, 2)
            },
            'herbicide_usage': herbicide_usage_formatted,
            'invasive_species_targeted': invasive_species_formatted,
            'daily_trends': daily_data,
            'business_breakdown': business_data,
            'issues': {
                'total_issues': issues_count,
                'issue_details': applications_with_issues
            },
            'date_range': {
                'start_date': start_date_str or 'All time',
                'end_date': end_date_str or 'All time'
            }
        }

        return JsonResponse(response_data)

    except Exception as e:
        return JsonResponse({'error': f'Server error: {str(e)}'}, status=500)


@login_required
def analytics_api_herbicide_detailed(request):
    """
    Extended herbicide analysis with more granular insights
    """
    try:
        user_business = request.user if hasattr(request.user, 'name') else None
        is_hq = request.user.is_staff or request.user.is_superuser

        # Get date parameters - make them optional
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')

        # Base filter - start with no date filter
        production_filter = Q()

        # Only add date filter if dates are provided
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                production_filter &= Q(production_data__activity_date__range=[start_date, end_date])
            except ValueError:
                return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

        if not is_hq and user_business:
            production_filter &= Q(production_data__business=user_business)

        herbicide_data = models.HerbicideApplication.objects.filter(
            production_filter
        ).select_related('production_data', 'production_data__business')

        # Advanced analytics
        herbicide_combinations = Counter()
        species_herbicide_effectiveness = defaultdict(lambda: defaultdict(list))
        monthly_trends = defaultdict(lambda: {
            'applications': 0,
            'area': 0,
            'volume': 0,
            'issues': 0
        })

        for application in herbicide_data:
            # Herbicide combination analysis
            if application.herbicide_types and len(application.herbicide_types) > 1:
                combo = tuple(sorted(application.herbicide_types))
                herbicide_combinations[combo] += 1

            # Species-herbicide effectiveness (based on issue reports)
            if application.invasive_species_targeted and application.herbicide_types:
                for species in application.invasive_species_targeted:
                    for herbicide in application.herbicide_types:
                        effectiveness_score = 1 if not application.issues_experienced else 0
                        species_herbicide_effectiveness[species][herbicide].append(effectiveness_score)

            # Monthly trends
            month_key = application.production_data.activity_date.strftime('%Y-%m')
            monthly_trends[month_key]['applications'] += 1
            if application.total_area_covered:
                monthly_trends[month_key]['area'] += float(application.total_area_covered)
            if application.herbicide_amounts:
                total_volume = sum(float(amt) for amt in application.herbicide_amounts.values() if amt)
                monthly_trends[month_key]['volume'] += total_volume
            if application.issues_experienced:
                monthly_trends[month_key]['issues'] += 1

        # Format effectiveness data
        effectiveness_analysis = {}
        herbicide_type_dict = dict(models.HerbicideApplication.HERBICIDE_TYPE_CHOICES)
        species_dict = dict(models.HerbicideApplication.INVASIVE_SPECIES_CHOICES)

        for species, herbicides in species_herbicide_effectiveness.items():
            effectiveness_analysis[species] = {}
            for herbicide, scores in herbicides.items():
                avg_effectiveness = sum(scores) / len(scores) * 100 if scores else 0
                effectiveness_analysis[species][herbicide] = {
                    'effectiveness_percentage': round(avg_effectiveness, 2),
                    'sample_size': len(scores),
                    'herbicide_display': herbicide_type_dict.get(herbicide, herbicide),
                    'species_display': species_dict.get(species, species)
                }

        # Format combination data
        popular_combinations = [
            {
                'combination': [herbicide_type_dict.get(h, h) for h in combo],
                'usage_count': count
            }
            for combo, count in herbicide_combinations.most_common(10)
        ]

        # Format monthly data
        monthly_data = [
            {
                'month': month,
                'applications': data['applications'],
                'area_hectares': round(data['area'], 2),
                'volume_litres': round(data['volume'], 2),
                'issues': data['issues'],
                'issue_rate': round((data['issues'] / data['applications'] * 100), 2) if data['applications'] > 0 else 0
            }
            for month, data in sorted(monthly_trends.items())
        ]

        detailed_response = {
            'herbicide_combinations': popular_combinations,
            'effectiveness_analysis': effectiveness_analysis,
            'monthly_trends': monthly_data,
            'date_range': {
                'start_date': start_date_str or 'All time',
                'end_date': end_date_str or 'All time'
            }
        }

        return JsonResponse(detailed_response)

    except Exception as e:
        return JsonResponse({'error': f'Server error: {str(e)}'}, status=500)

@login_required
def analytics_export(request):
    """Export analytics data as CSV"""
    from django.http import HttpResponse
    import csv
    user_business = request.user if hasattr(request.user, 'name') else None
    is_hq = request.user.is_staff or request.user.is_superuser

    start_date = datetime.strptime(request.GET.get('start_date'), '%Y-%m-%d').date()
    end_date = datetime.strptime(request.GET.get('end_date'), '%Y-%m-%d').date()
    section = request.GET.get('section', 'overview')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="analytics_{section}_{start_date}_to_{end_date}.csv"'

    writer = csv.writer(response)

    # Base filter
    production_filter = Q(activity_date__range=[start_date, end_date])
    if not is_hq and user_business:
        production_filter &= Q(business=user_business)

    if section == 'overview':
        writer.writerow(['Date', 'Business', 'Province', 'Activities', 'Total Revenue'])

        production_data = ProductionData.objects.filter(production_filter).select_related('business')

        for prod in production_data:
            # Calculate revenue for this production entry
            total_revenue = 0

            # Charcoal revenue
            if hasattr(prod, 'charcoal_sales'):
                total_revenue += float(prod.charcoal_sales.revenue or 0)

            # Crop revenue
            if hasattr(prod, 'crop_farming'):
                total_revenue += prod.crop_farming.total_revenue

            # Firewood revenue
            if hasattr(prod, 'firewood_sales'):
                total_revenue += float(prod.firewood_sales.revenue or 0)

            writer.writerow([
                prod.activity_date,
                prod.business.name,
                prod.business.get_province_display(),
                ', '.join(prod.activities),
                total_revenue
            ])

    elif section == 'crop-farming':
        writer.writerow(['Date', 'Business', 'Crops', 'Hectares Worked', 'Harvested (kg)', 'Sold (kg)', 'Revenue (R)'])

        crop_farming = CropFarming.objects.filter(
            production_data__activity_date__range=[start_date, end_date]
        ).select_related('production_data__business').prefetch_related('which_crop')

        if not is_hq and user_business:
            crop_farming = crop_farming.filter(production_data__business=user_business)

        for cf in crop_farming:
            crops = ', '.join([crop.crop_type for crop in cf.which_crop.all()])
            writer.writerow([
                cf.date,
                cf.production_data.business.name,
                crops,
                cf.area_worked_hectares,
                cf.total_harvested_kg,
                cf.total_sold_kg,
                cf.total_revenue
            ])

    return response



def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip



def get_user_ip(request):
    """Get user's IP address for agreement signing"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')

    return JsonResponse({'ip': ip})


@login_required
def agreement_modal_view(request):
    """Render the agreement modal template"""
    agreement, created = ServiceProviderAgreement.objects.get_or_create(user=request.user)

    context = {
        'agreement': agreement,
        'pending': agreement.pending_agreements,
    }

    return render(request, 'agreements/agreement_modal.html', context)
# In your views.py, update these functions:

@login_required
def check_agreements(request):
    """Check which agreements are pending for the user"""
    agreement, created = ServiceProviderAgreement.objects.get_or_create(user=request.user)

    # Build pending list manually to ensure it works
    pending = []
    if not agreement.user_agreement:
        pending.append('user_agreement')
    if not agreement.privacy_policy:
        pending.append('privacy_policy')
    if not agreement.terms_of_service:
        pending.append('terms_of_service')

    all_signed = len(pending) == 0

    return JsonResponse({
        'all_signed': all_signed,
        'pending': pending,
        'details': {
            'user_agreement': agreement.user_agreement or False,
            'privacy_policy': agreement.privacy_policy or False,
            'terms_of_service': agreement.terms_of_service or False,
        }
    })

@login_required
@require_http_methods(["POST"])
def accept_agreement(request):
    """Accept a single agreement via AJAX"""
    data = json.loads(request.body)
    agreement_type = data.get('agreement_type')
    accepted = data.get('accepted', False)

    if agreement_type not in ['user_agreement', 'privacy_policy', 'terms_of_service']:
        return JsonResponse({'success': False, 'error': 'Invalid agreement type'})

    agreement, created = ServiceProviderAgreement.objects.get_or_create(user=request.user)

    # Update the specific agreement
    setattr(agreement, agreement_type, accepted)
    if accepted:
        setattr(agreement, f"{agreement_type}_date", timezone.now())
        setattr(agreement, f"{agreement_type}_ip", get_client_ip(request))

    agreement.save()

    return JsonResponse({
        'success': True,
        'all_signed': agreement.all_agreements_signed,
        'pending': agreement.pending_agreements
    })


@login_required
@require_http_methods(["POST"])
def accept_all_agreements(request):
    """Accept all agreements at once"""
    try:
        # Parse JSON body
        data = json.loads(request.body)

        agreement, created = ServiceProviderAgreement.objects.get_or_create(user=request.user)

        current_time = timezone.now()
        client_ip = get_client_ip(request)

        # Update all agreements
        agreement.user_agreement = True
        agreement.user_agreement_date = current_time
        agreement.user_agreement_ip = client_ip

        agreement.privacy_policy = True
        agreement.privacy_policy_date = current_time
        agreement.privacy_policy_ip = client_ip

        agreement.terms_of_service = True
        agreement.terms_of_service_date = current_time
        agreement.terms_of_service_ip = client_ip

        agreement.save()

        return JsonResponse({
            'success': True,
            'message': 'All agreements accepted successfully'
        })
    except json.JSONDecodeError as e:
        return JsonResponse({
            'success': False,
            'error': f'Invalid JSON: {str(e)}'
        }, status=400)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'error': f'Server error: {str(e)}'
        }, status=500)


def agreement_status(request):
    """Check overall agreement status for the user"""
    agreement, created = ServiceProviderAgreement.objects.get_or_create(user=request.user)

    return JsonResponse({
        'all_signed': agreement.all_agreements_signed,
        'pending': agreement.pending_agreements
    })


def superuser_required(view_func):
    """Decorator to ensure user is a superuser"""
    decorated_view = user_passes_test(
        lambda u: u.is_superuser,
        login_url='/login/',
        redirect_field_name='next'
    )(view_func)
    return decorated_view


@method_decorator(superuser_required, name='dispatch')
class SuperuserDashboardView(TemplateView):
    """Main dashboard for superusers with system-wide overview"""
    template_name = 'admin/superuser_dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # System-wide statistics
        context['total_businesses'] = Business.objects.count()
        context['active_businesses'] = Business.objects.filter(is_active=True).count()
        context['total_reports'] = ProductionData.objects.count()
        context['reports_this_month'] = ProductionData.objects.filter(
            activity_date__gte=timezone.now().replace(day=1)
        ).count()

        # Recent activity
        context['recent_reports'] = ProductionData.objects.select_related(
            'business'
        ).order_by('-created_at')[:10]

        # Business activity summary
        business_stats = Business.objects.annotate(
            report_count=Count('production_data'),
            last_report=Max('production_data__activity_date')
        ).order_by('-report_count')[:10]
        context['top_businesses'] = business_stats

        # Province distribution
        province_stats = Business.objects.values('province').annotate(
            count=Count('id')
        ).order_by('-count')
        context['province_stats'] = province_stats

        return context


@method_decorator(superuser_required, name='dispatch')
class BusinessManagementView(ListView):
    """List and manage all businesses"""
    model = Business
    template_name = 'admin/business_management.html'
    context_object_name = 'businesses'
    paginate_by = 20

    def get_queryset(self):
        queryset = Business.objects.annotate(
            report_count=Count('production_data'),
            last_report_date=Max('production_data__activity_date')
        ).order_by('-date_joined')

        # Search functionality
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(email__icontains=search) |
                Q(phone__icontains=search)
            )

        # Province filter
        province = self.request.GET.get('province', '')
        if province:
            queryset = queryset.filter(province=province)

        # Status filter
        status = self.request.GET.get('status', '')
        if status == 'active':
            queryset = queryset.filter(is_active=True)
        elif status == 'inactive':
            queryset = queryset.filter(is_active=False)

        return queryset

    def get_context_data(self, **kwargs):
        from . models import PROVINCE_CHOICES
        context = super().get_context_data(**kwargs)
        context['provinces'] = PROVINCE_CHOICES
        context['search_query'] = self.request.GET.get('search', '')
        context['selected_province'] = self.request.GET.get('province', '')
        context['selected_status'] = self.request.GET.get('status', '')
        return context


@method_decorator(superuser_required, name='dispatch')
class BusinessEditView(UpdateView):
    """Edit business details"""
    model = Business
    template_name = 'admin/business_edit.html'
    fields = ['name', 'email', 'province', 'phone', 'address', 'is_active']
    success_url = reverse_lazy('GBVC_database:business_management')

    def form_valid(self, form):
        messages.success(self.request, f"Business '{form.instance.name}' updated successfully!")
        return super().form_valid(form)



class BusinessUpdateView(LoginRequiredMixin, UpdateView):
    """Allow users to edit their own business details."""
    model = Business
    form_class = BusinessUpdateForm
    template_name = 'registration/business_edit.html'
    success_url = reverse_lazy('GBVC_database:dashboard')  # Or wherever you want to redirect

    def get_object(self, queryset=None):
        """Users can only edit their own business (the logged-in user)."""
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, f"Business '{form.instance.name}' updated successfully!")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Please correct the errors below.")
        return super().form_invalid(form)


class AdminBusinessUpdateView(LoginRequiredMixin, UpdateView):
    """Admin view to edit any business (staff only)."""
    model = Business
    form_class = BusinessUpdateForm
    template_name = 'registration/business_edit.html'
    success_url = reverse_lazy('GBVC_database:business_management')

    def dispatch(self, request, *args, **kwargs):
        """Only allow staff/admin users."""
        if not request.user.is_staff:
            messages.error(request, "You don't have permission to edit other businesses.")
            return redirect('GBVC_database:dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_object(self, queryset=None):
        """Get business by pk from URL."""
        return get_object_or_404(Business, pk=self.kwargs['pk'])

    def form_valid(self, form):
        messages.success(self.request, f"Business '{form.instance.name}' updated successfully!")
        return super().form_valid(form)



class BusinessPasswordChangeView(LoginRequiredMixin, FormView):
    """Allow users to change their password."""
    template_name = 'registration/password_change.html'
    form_class = BusinessPasswordChangeForm
    success_url = reverse_lazy('GBVC_database:dashboard')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.save()
        # Keep user logged in after password change
        update_session_auth_hash(self.request, self.request.user)
        messages.success(self.request, "Your password has been changed successfully!")
        return super().form_valid(form)

@superuser_required
def toggle_business_status(request, pk):
    """Toggle business active/inactive status"""
    if request.method == 'POST':
        business = get_object_or_404(Business, pk=pk)
        business.is_active = not business.is_active
        business.save()

        status = "activated" if business.is_active else "deactivated"
        messages.success(request, f"Business '{business.name}' has been {status}.")

    return redirect('GBVC_database:business_management')


@method_decorator(superuser_required, name='dispatch')
class ProductionDataManagementView(ListView):
    """List and manage all production data"""
    model = ProductionData
    template_name = 'admin/production_management.html'
    context_object_name = 'production_reports'
    paginate_by = 25

    def get_queryset(self):
        queryset = ProductionData.objects.select_related(
            'business'
        ).prefetch_related(
            'land_restoration',
            'crop_farming',
            'charcoal_production',
            'herbicide_application'
        ).order_by('-activity_date', '-created_at')

        # Search by business name or email
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(business__name__icontains=search) |
                Q(email__icontains=search)
            )

        # Date range filter
        date_from = self.request.GET.get('date_from', '')
        date_to = self.request.GET.get('date_to', '')

        if date_from:
            try:
                queryset = queryset.filter(
                    activity_date__gte=datetime.strptime(date_from, '%Y-%m-%d').date()
                )
            except ValueError:
                pass

        if date_to:
            try:
                queryset = queryset.filter(
                    activity_date__lte=datetime.strptime(date_to, '%Y-%m-%d').date()
                )
            except ValueError:
                pass

        # Province filter
        province = self.request.GET.get('province', '')
        if province:
            queryset = queryset.filter(province=province)

        # Activity filter
        activity = self.request.GET.get('activity', '')
        if activity:
            queryset = queryset.filter(activities__contains=activity)

        return queryset

    def get_context_data(self, **kwargs):
        from . models import PROVINCE_CHOICES, ACTIVITY_CHOICES
        context = super().get_context_data(**kwargs)
        context['provinces'] = PROVINCE_CHOICES
        context['activities'] = ACTIVITY_CHOICES
        context['search_query'] = self.request.GET.get('search', '')
        context['date_from'] = self.request.GET.get('date_from', '')
        context['date_to'] = self.request.GET.get('date_to', '')
        context['selected_province'] = self.request.GET.get('province', '')
        context['selected_activity'] = self.request.GET.get('activity', '')

        # Summary statistics for filtered data
        queryset = self.get_queryset()
        context['total_filtered'] = queryset.count()
        context['unique_businesses'] = queryset.values('business').distinct().count()

        return context


@superuser_required
def delete_production_report(request, pk):
    """Delete a production report"""
    if request.method == 'POST':
        report = get_object_or_404(ProductionData, pk=pk)
        business_name = report.business.name
        report_date = report.activity_date
        report.delete()

        messages.success(
            request,
            f"Report from {business_name} on {report_date} has been deleted."
        )

    return redirect('GBVC_database:production_management')


@method_decorator(superuser_required, name='dispatch')
class ProductionDataDetailView(DetailView):
    """Detailed view of a production report for superusers"""
    model = ProductionData
    template_name = 'admin/production_detail.html'
    context_object_name = 'report'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        report = self.object

        # Get all related data
        context['has_land_restoration'] = hasattr(report, 'land_restoration')
        context['has_crop_farming'] = hasattr(report, 'crop_farming')
        context['has_herbicide'] = hasattr(report, 'herbicide_application')
        context['has_charcoal'] = hasattr(report, 'charcoal_production')
        context['has_briquette'] = hasattr(report, 'briquette_production')
        context['has_biochar'] = hasattr(report, 'biochar_production')
        context['has_animal_feed'] = hasattr(report, 'animal_feed_production')
        context['has_firewood'] = hasattr(report, 'firewood_production')
        context['has_bush_clearing'] = hasattr(report, 'bush_clearing')

        return context


@superuser_required
def system_analytics_dashboard(request):
    """System-wide analytics dashboard for superusers"""
    return render(request, 'admin/analytics_dashboard.html', {
        'is_superuser': True,
        'date_range_options': [
            ('7', 'Last 7 Days'),
            ('30', 'Last 30 Days'),
            ('90', 'Last 90 Days'),
            ('365', 'Last Year'),
            ('all', 'All Time'),
        ]
    })



@login_required
def dash_analytics_view(request):
    """
    View to display the Dash analytics dashboard.
    Embedded as iframe.
    """
    is_admin = request.user.is_staff or request.user.is_superuser

    # Get user context
    if hasattr(request.user, 'name'):
        business_name = request.user.name
        cohort = request.user.cohort_name or 'unknown'
        province = request.user.province or 'unknown'
    else:
        business_name = "Admin"
        cohort = "all"
        province = "all"

    context = {
        'dash_url': 'http://127.0.0.1:8050/dash/analytics/',
        'is_admin': is_admin,
        'business_name': business_name,
        'cohort': cohort,
        'province': province,
    }

    return render(request, 'analytics/dash_analytics.html', context)

@superuser_required
def export_all_data(request):
    """Export all production data to CSV"""
    from django.http import HttpResponse
    import csv
    from datetime import datetime

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="all_production_data_{datetime.now().strftime("%Y%m%d")}.csv"'

    writer = csv.writer(response)

    # Write header
    writer.writerow([
        'Report ID', 'Business Name', 'Province', 'Email', 'Activity Date',
        'Activities', 'Created At', 'Impact Story', 'Comments'
    ])

    # Get date range if provided
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')

    queryset = ProductionData.objects.select_related('business').order_by('-activity_date')

    if date_from:
        try:
            queryset = queryset.filter(
                activity_date__gte=datetime.strptime(date_from, '%Y-%m-%d').date()
            )
        except ValueError:
            pass

    if date_to:
        try:
            queryset = queryset.filter(
                activity_date__lte=datetime.strptime(date_to, '%Y-%m-%d').date()
            )
        except ValueError:
            pass

    # Write data rows
    for report in queryset:
        writer.writerow([
            report.id,
            report.business.name,
            report.get_province_display(),
            report.email,
            report.activity_date,
            ', '.join(report.activities) if isinstance(report.activities, list) else report.activities,
            report.created_at.strftime('%Y-%m-%d %H:%M'),


        ])

    return response


@superuser_required
def bulk_operations(request):
    """Handle bulk operations on production data"""
    if request.method == 'POST':
        action = request.POST.get('action')
        selected_ids = request.POST.getlist('selected_reports')

        if not selected_ids:
            messages.warning(request, "No reports selected.")
            return redirect('GBVC_database:production_management')

        if action == 'delete':
            count = ProductionData.objects.filter(id__in=selected_ids).delete()[0]
            messages.success(request, f"Successfully deleted {count} report(s).")

        elif action == 'export':
            # Redirect to export with selected IDs
            ids_param = ','.join(selected_ids)
            return redirect(f"{reverse('GBVC_database:export_all_data')}?ids={ids_param}")

    return redirect('GBVC_database:production_management')
