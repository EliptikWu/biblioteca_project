"""
Configuración del entorno para behave-django
"""
import os
import django
from behave import fixture, use_fixture
from django.test.runner import DiscoverRunner
from django.test.utils import setup_test_environment, teardown_test_environment


def before_all(context):
    """
    Se ejecuta antes de todas las features
    """
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    django.setup()
    setup_test_environment()
    context.test_runner = DiscoverRunner()
    context.test_runner.setup_test_environment()
    context.old_db_config = context.test_runner.setup_databases()


def after_all(context):
    """
    Se ejecuta después de todas las features
    """
    context.test_runner.teardown_databases(context.old_db_config)
    context.test_runner.teardown_test_environment()
    teardown_test_environment()


def before_scenario(context, scenario):
    """
    Se ejecuta antes de cada escenario
    """
    pass


def after_scenario(context, scenario):
    """
    Se ejecuta después de cada escenario
    """
    pass
