
import {
  Component,
  OnInit,
  signal,
  computed,
  inject
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './app.html',
  styleUrl: './app.css'
})
export class App implements OnInit {

  private http = inject(HttpClient);

  dashboard = signal<any>({});
  findings = signal<any[]>([]);
  selectedFinding = signal<any>(null);
  auditHistory = signal<any[]>([]);

  loading = signal(false);
  processing = signal(false);
  reviewing = signal(false);
  editing = signal(false);

  message = signal('');
  error = signal('');

  statusFilter = signal('ALL');
  severityFilter = signal('ALL');
  documentFilter = signal('ALL');

  selectedFile: File | null = null;

  reviewer = 'Compliance Officer';
  comments = '';

  editAction = '';
  editSeverity = '';
  editCompliance = '';
  editGap = '';

  // Offline regulatory library

  regulatoryLibrary = signal<any[]>([]);
  selectedRegulation = '';

  // Deadline tracker

  deadlineTracker = signal<any>({
    summary: {},
    deadlines: [],
    ongoing_requirements: [],
    unclassified_requirements: []
  });

  deadlineError = signal('');

  // Policy amendment

  amendment = signal<any>(null);
  generatingAmendment = signal(false);
  amendmentError = signal('');

  analyzedDocuments = computed(() => {

    return [...new Set(
      this.findings()
        .map(item => item.document_name)
        .filter(Boolean)
    )];

  });

  filteredFindings = computed(() => {

    return this.findings().filter(item => {

      const statusMatches =
        this.statusFilter() === 'ALL' ||
        item.status === this.statusFilter();

      const severityMatches =
        this.severityFilter() === 'ALL' ||
        item.severity === this.severityFilter();

      const documentMatches =
        this.documentFilter() === 'ALL' ||
        item.document_name === this.documentFilter();

      return statusMatches &&
             severityMatches &&
             documentMatches;
    });

  });

  ngOnInit(): void {

    this.refresh();
    this.loadRegulatoryLibrary();

  }

  // Dashboard refresh

  async refresh(): Promise<void> {

    this.loading.set(true);

    try {

      const [dashboard, findings] =
        await Promise.all([

          firstValueFrom(
            this.http.get<any>('/api/dashboard')
          ),

          firstValueFrom(
            this.http.get<any[]>('/api/findings')
          )

        ]);

      this.dashboard.set(dashboard);
      this.findings.set(findings);

    } catch (err: any) {

      this.error.set(
        this.getError(
          err,
          'Unable to load dashboard'
        )
      );

    } finally {

      await this.loadDeadlineTracker();
      this.loading.set(false);

    }
  }

  // Load deadline tracker

  async loadDeadlineTracker(): Promise<void> {

    this.deadlineError.set('');

    try {

      const response = await firstValueFrom(
        this.http.get<any>('/api/deadlines')
      );

      this.deadlineTracker.set(response);

    } catch (err: any) {

      this.deadlineError.set(
        this.getError(
          err,
          'Unable to load regulatory deadlines'
        )
      );

    }
  }

  // Open finding from deadline tracker

  async openDeadlineFinding(
    findingId: string
  ): Promise<void> {

    const finding = this.findings().find(
      item => item.id === findingId
    );

    if (finding) {
      await this.openFinding(finding);
    } else {
      this.error.set('Finding not available');
    }
  }

  // PDF selection

  selectFile(event: Event): void {

    const input = event.target as HTMLInputElement;

    this.selectedFile =
      input.files?.[0] || null;

    this.error.set('');
    this.message.set('');

  }

  // PDF analysis

  async uploadPdf(): Promise<void> {

    if (
      !this.selectedFile ||
      this.processing() ||
      this.generatingAmendment()
    ) {
      return;
    }

    this.processing.set(true);
    this.message.set('');
    this.error.set('');

    const formData = new FormData();

    formData.append(
      'file',
      this.selectedFile
    );

    try {

      const response = await firstValueFrom(
        this.http.post<any>(
          '/api/regulations/analyze',
          formData
        )
      );

      await this.handleAnalysisResponse(response);

    } catch (err: any) {

      this.error.set(
        this.getError(err, 'PDF analysis failed')
      );

    } finally {

      this.processing.set(false);

    }
  }

  // Offline regulatory library

  async loadRegulatoryLibrary(): Promise<void> {

    try {

      const documents = await firstValueFrom(
        this.http.get<any[]>(
          '/api/regulations/library'
        )
      );

      this.regulatoryLibrary.set(documents);

    } catch (err: any) {

      this.error.set(
        this.getError(
          err,
          'Unable to load regulatory library'
        )
      );

    }
  }

  async analyzeLibraryDocument(): Promise<void> {

    if (
      !this.selectedRegulation ||
      this.processing() ||
      this.generatingAmendment()
    ) {
      return;
    }

    this.processing.set(true);
    this.error.set('');
    this.message.set('');

    try {

      const response = await firstValueFrom(
        this.http.post<any>(
          '/api/regulations/library/' +
          encodeURIComponent(
            this.selectedRegulation
          ) +
          '/analyze',
          {}
        )
      );

      await this.handleAnalysisResponse(response);

    } catch (err: any) {

      this.error.set(
        this.getError(
          err,
          'Regulatory analysis failed'
        )
      );

    } finally {

      this.processing.set(false);

    }
  }

  // Common analysis response

  async handleAnalysisResponse(
    response: any
  ): Promise<void> {

    if (response.findings_saved === false) {

      this.error.set(
        'Analysis status: ' +
        response.analysis_status +
        '. ' +
        (response.sections_failed || 0) +
        ' sections failed. Findings were not saved.'
      );

      return;
    }

    this.message.set(
      'Analysis completed successfully. ' +
      (response.total_obligations || 0) +
      ' regulatory findings generated.'
    );

    this.statusFilter.set('ALL');
    this.severityFilter.set('ALL');
    this.documentFilter.set('ALL');

    await this.refresh();

  }

  // Finding details

  async openFinding(item: any): Promise<void> {

    this.selectedFinding.set(item);
    this.auditHistory.set([]);
    this.editing.set(false);

    this.amendment.set(null);
    this.amendmentError.set('');

    this.error.set('');
    this.comments = '';

    try {

      const [finding, audit] =
        await Promise.all([

          firstValueFrom(
            this.http.get<any>(
              '/api/findings/' + item.id
            )
          ),

          firstValueFrom(
            this.http.get<any[]>(
              '/api/findings/' +
              item.id +
              '/audit'
            )
          )

        ]);

      if (
        this.selectedFinding()?.id === item.id
      ) {

        this.selectedFinding.set(finding);
        this.auditHistory.set(audit);

      }

    } catch (err: any) {

      this.error.set(
        this.getError(
          err,
          'Unable to load finding details'
        )
      );

    }
  }

  closeFinding(): void {

    this.selectedFinding.set(null);
    this.auditHistory.set([]);
    this.editing.set(false);

    this.amendment.set(null);
    this.amendmentError.set('');

    this.comments = '';

  }

  // Generate policy amendment

  async generatePolicyAmendment(): Promise<void> {

    const item = this.selectedFinding();

    if (
      !item ||
      this.generatingAmendment() ||
      this.processing() ||
      this.reviewing()
    ) {
      return;
    }

    this.generatingAmendment.set(true);
    this.amendment.set(null);
    this.amendmentError.set('');

    try {

      const response = await firstValueFrom(
        this.http.post<any>(
          '/api/findings/' +
          item.id +
          '/amendment',
          {}
        )
      );

      if (
        this.selectedFinding()?.id === item.id
      ) {

        this.amendment.set(response);

      }

    } catch (err: any) {

      if (
        this.selectedFinding()?.id === item.id
      ) {

        this.amendmentError.set(
          this.getError(
            err,
            'Unable to generate policy amendment'
          )
        );

      }

    } finally {

      this.generatingAmendment.set(false);

    }
  }

  // Download policy draft

  downloadAmendment(): void {

    const draft = this.amendment();

    if (!draft) {
      return;
    }

    const content = [

      'REGINTEL AI - DRAFT POLICY AMENDMENT',

      '',

      'Title: ' + draft.amendment_title,

      'Document: ' + draft.document_name,

      'Clause: ' + draft.clause_number,

      'Owner: ' + draft.owner,

      'Severity: ' + draft.severity,

      'Generated by: ' + draft.generated_by,

      'Generation method: ' +
        draft.generation_method,

      '',

      'EXISTING POLICY',

      draft.existing_policy_summary,

      '',

      'PROPOSED POLICY',

      draft.proposed_policy_text,

      '',

      'RATIONALE',

      draft.rationale,

      '',

      'IMPLEMENTATION STEPS',

      ...(draft.implementation_steps || []).map(
        (step: string, index: number) =>
          (index + 1) + '. ' + step
      ),

      '',

      'VALIDATION REQUIRED',

      draft.validation_required,

      '',

      draft.generation_warning || '',

      'DRAFT ONLY - Human review required.'

    ].join('\n');

    const blob = new Blob(
      [content],
      { type: 'text/plain;charset=utf-8' }
    );

    const url = URL.createObjectURL(blob);

    const link = document.createElement('a');

    link.href = url;
    link.download = 'RegIntel_Policy_Amendment.txt';

    document.body.appendChild(link);

    link.click();
    link.remove();

    setTimeout(
      () => URL.revokeObjectURL(url),
      1000
    );

  }

  // Edit finding

  startEdit(): void {

    const item = this.selectedFinding();

    if (!item) {
      return;
    }

    this.editAction =
      item.recommended_action || '';

    this.editSeverity =
      item.severity || 'MEDIUM';

    this.editCompliance =
      item.compliance_status || 'REVIEW_REQUIRED';

    this.editGap =
      item.gap_description || '';

    this.editing.set(true);

  }

  cancelEdit(): void {

    this.editing.set(false);

  }

  // Compliance officer review

  async review(action: string): Promise<void> {

    const item = this.selectedFinding();

    if (
      !item ||
      this.reviewing() ||
      this.generatingAmendment()
    ) {
      return;
    }

    this.error.set('');
    this.message.set('');

    if (!this.reviewer.trim()) {

      this.error.set('Reviewer name is required.');

      return;
    }

    if (
      (action === 'EDIT' ||
       action === 'REJECT') &&
      !this.comments.trim()
    ) {

      this.error.set(
        'Review comments are required.'
      );

      return;
    }

    this.reviewing.set(true);

    const payload: any = {

      action: action.toLowerCase(),
      reviewer: this.reviewer.trim(),
      comments: this.comments.trim()

    };

    if (action === 'EDIT') {

      payload.changes = {

        recommended_action: this.editAction,
        severity: this.editSeverity,
        compliance_status: this.editCompliance,
        gap_description: this.editGap

      };

    }

    try {

      await firstValueFrom(
        this.http.post<any>(
          '/api/findings/' +
          item.id +
          '/review',
          payload
        )
      );

      this.message.set(
        'Review action completed successfully.'
      );

      await this.refresh();

      if (
        this.selectedFinding()?.id === item.id
      ) {

        await this.openFinding(item);

      }

    } catch (err: any) {

      this.error.set(
        this.getError(err, 'Review action failed')
      );

    } finally {

      this.reviewing.set(false);

    }
  }

  // Dashboard distribution

  percentage(value: number): number {

    const total =
      this.dashboard().active_findings || 0;

    if (!total) {
      return 0;
    }

    return (value || 0) / total * 100;

  }

  formatLabel(value: any): string {

    return String(value || 'Not available')
      .replace(/_/g, ' ');

  }

  private getError(
    err: any,
    fallback: string
  ): string {

    const detail = err?.error?.detail;

    return typeof detail === 'string'
      ? detail
      : fallback;

  }

}