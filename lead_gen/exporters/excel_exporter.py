import pandas as pd
import os
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

class ExcelExporter:
    def __init__(self, output_path):
        self.output_path = output_path
        self.header_fill = PatternFill(start_color="1F4E28", end_color="1F4E28", fill_type="solid")
        self.header_font = Font(color="FFFFFF", bold=True)

        self.alta_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
        self.media_fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
        self.bassa_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")

    def export(self, leads):
        if not leads:
            print("Nessun lead da esportare.")
            return

        df = pd.DataFrame(leads)

        # Sort by OPPORTUNITA (ALTA > MEDIA > BASSA) and SCORE_NUMERICO DESC
        opp_order = {"ALTA": 0, "MEDIA": 1, "BASSA": 2}
        df['opp_rank'] = df['OPPORTUNITA'].map(opp_order)
        df = df.sort_values(by=['opp_rank', 'SCORE_NUMERICO'], ascending=[True, False]).drop(columns=['opp_rank'])

        with pd.ExcelWriter(self.output_path, engine='openpyxl') as writer:
            # Sheet 1: Tutti i Lead
            df.to_excel(writer, sheet_name="Tutti i Lead", index=False)
            self._format_sheet(writer.sheets["Tutti i Lead"], df)

            # Sheet 2: Alta Opportunità
            alta_df = df[df['OPPORTUNITA'] == 'ALTA'].copy()
            if not alta_df.empty:
                alta_df.insert(0, "PRIORITA_CONTATTO", range(1, len(alta_df) + 1))
                alta_df.to_excel(writer, sheet_name="Alta Opportunità", index=False)
                self._format_sheet(writer.sheets["Alta Opportunità"], alta_df)

            # Sheet 3: Riepilogo
            self._create_summary_sheet(writer, df)

    def _format_sheet(self, ws, df):
        # Header formatting
        for cell in ws[1]:
            cell.fill = self.header_fill
            cell.font = self.header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            ws.row_dimensions[1].height = 25

        # Row colors based on OPPORTUNITA
        opp_col_idx = None
        for idx, cell in enumerate(ws[1]):
            if cell.value == "OPPORTUNITA":
                opp_col_idx = idx + 1
                break

        if opp_col_idx:
            for row_idx in range(2, ws.max_row + 1):
                opp_val = ws.cell(row=row_idx, column=opp_col_idx).value
                fill = None
                if opp_val == "ALTA": fill = self.alta_fill
                elif opp_val == "MEDIA": fill = self.media_fill
                elif opp_val == "BASSA": fill = self.bassa_fill

                if fill:
                    for col_idx in range(1, ws.max_column + 1):
                        ws.cell(row=row_idx, column=col_idx).fill = fill

        # Auto-width and filter
        for i, col in enumerate(df.columns):
            max_len = max(df[col].astype(str).map(len).max(), len(col)) + 2
            max_len = min(max_len, 50)
            max_len = max(max_len, 12)
            ws.column_dimensions[get_column_letter(i+1)].width = max_len

        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

    def _create_summary_sheet(self, writer, df):
        ws = writer.book.create_sheet("Riepilogo")

        total = len(df)
        alta = len(df[df['OPPORTUNITA'] == 'ALTA'])
        media = len(df[df['OPPORTUNITA'] == 'MEDIA'])
        bassa = len(df[df['OPPORTUNITA'] == 'BASSA'])

        emails = len(df[df['email'] != 'N/D'])
        no_site = len(df[df['sito_web'] == 'ASSENTE'])
        fb_only = len(df[df['tecnologia_sito'] == 'Solo Facebook'])

        rows = [
            ["RIEPILOGO PIPELINE LEAD GEN", ""],
            ["Data esecuzione", datetime.now().strftime("%d/%m/%Y %H:%M")],
            ["Lead totali estratti", total],
            ["", ""],
            ["QUALITÀ LEAD", ""],
            ["ALTA opportunità", f"{alta} ({alta/total*100:.1f}%)" if total else "0"],
            ["MEDIA opportunità", f"{media} ({media/total*100:.1f}%)" if total else "0"],
            ["BASSA opportunità", f"{bassa} ({bassa/total*100:.1f}%)" if total else "0"],
            ["", ""],
            ["DATI TROVATI", ""],
            ["Email trovate", f"{emails} ({emails/total*100:.1f}%)" if total else "0"],
            ["Lead senza sito web", no_site],
            ["Lead con solo Facebook", fb_only],
            ["", ""],
        ]

        # Top 3 Sectors (ALTA)
        if total > 0:
            top_sectors = df[df['OPPORTUNITA'] == 'ALTA']['categoria_principale'].value_counts().head(3)
            rows.append(["TOP 3 SETTORI (ALTA)", ""])
            for sect, count in top_sectors.items():
                rows.append([sect, count])
            rows.append(["", ""])

            top_cities = df[df['OPPORTUNITA'] == 'ALTA']['citta'].value_counts().head(3)
            rows.append(["TOP 3 CITTÀ (ALTA)", ""])
            for city, count in top_cities.items():
                rows.append([city, count])
            rows.append(["", ""])

            rows.append(["TOP 10 QUICK WINS", "Score"])
            top_wins = df.sort_values(by='SCORE_NUMERICO', ascending=False).head(10)
            for _, row in top_wins.iterrows():
                rows.append([row['nome_attivita'], row['SCORE_NUMERICO']])

        for r_idx, row_data in enumerate(rows, 1):
            for c_idx, val in enumerate(row_data, 1):
                cell = ws.cell(row=r_idx, column=c_idx, value=val)
                if val in ["RIEPILOGO PIPELINE LEAD GEN", "QUALITÀ LEAD", "DATI TROVATI", "TOP 3 SETTORI (ALTA)", "TOP 3 CITTÀ (ALTA)", "TOP 10 QUICK WINS"]:
                    cell.font = Font(bold=True, color="1F4E28", size=12)

        ws.column_dimensions['A'].width = 40
        ws.column_dimensions['B'].width = 20
