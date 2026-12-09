from flask import jsonify

from models import report


def summary_report():
    return jsonify(report.summary()), 200


def user_report(user_id):
    return jsonify(report.user_report(user_id)), 200
