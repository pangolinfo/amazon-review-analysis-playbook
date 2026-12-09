"""Metric functions used when a caller has already paired gold and predictions.

The full annotation sheet's release scores stay 待测 in eval/run_eval.py.
Call these only on a scope that is actually paired, and label that scope.
"""

from __future__ import annotations


def cohens_kappa(labels_a: list[str], labels_b: list[str]) -> float:
    if len(labels_a) != len(labels_b) or not labels_a:
        raise ValueError("kappa needs two equal, non-empty label lists")
    labels = sorted(set(labels_a) | set(labels_b))
    count = len(labels_a)
    observed = sum(left == right for left, right in zip(labels_a, labels_b)) / count
    expected = 0.0
    for label in labels:
        expected += (labels_a.count(label) / count) * (labels_b.count(label) / count)
    if expected == 1:
        return 1.0 if observed == 1 else 0.0
    return (observed - expected) / (1 - expected)


def multilabel_f1(gold_sets: list[set[str]], predicted_sets: list[set[str]]) -> float:
    if len(gold_sets) != len(predicted_sets) or not gold_sets:
        raise ValueError("F1 needs paired non-empty set lists")
    true_positive = 0
    false_positive = 0
    false_negative = 0
    for gold, predicted in zip(gold_sets, predicted_sets):
        true_positive += len(gold & predicted)
        false_positive += len(predicted - gold)
        false_negative += len(gold - predicted)
    if true_positive == 0 and false_positive == 0 and false_negative == 0:
        return 1.0
    precision = true_positive / (true_positive + false_positive) if (true_positive + false_positive) else 0.0
    recall = true_positive / (true_positive + false_negative) if (true_positive + false_negative) else 0.0
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def accuracy(gold: list[str], predicted: list[str]) -> float:
    if len(gold) != len(predicted) or not gold:
        raise ValueError("accuracy needs paired non-empty lists")
    return sum(left == right for left, right in zip(gold, predicted)) / len(gold)


def recall(gold_positive: list[bool], predicted_positive: list[bool]) -> float:
    if len(gold_positive) != len(predicted_positive) or not gold_positive:
        raise ValueError("recall needs paired non-empty lists")
    relevant = sum(1 for item in gold_positive if item)
    if relevant == 0:
        raise ValueError("recall is undefined when gold has no positive cases")
    hit = sum(1 for gold, predicted in zip(gold_positive, predicted_positive) if gold and predicted)
    return hit / relevant
