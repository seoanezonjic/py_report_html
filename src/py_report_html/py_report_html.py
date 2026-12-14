import sys, re, os, json, math, zlib, warnings, glob, base64, random, copy
warnings.filterwarnings(action='ignore', category=FutureWarning, module="seaborn")
from io import StringIO, BytesIO
from collections import defaultdict
from importlib.resources import files

from mako.template import Template
#from pyvis.network import Network

from py_cmdtabs.cmdtabs import CmdTabs
import py_exp_calc.exp_calc as pxc

class Py_report_html:
    
    JS_FOLDER = "py_report_html.js"
    TEMPLATES = "py_report_html.templates"
    additional_templates = []
    #JS_FOLDER = os.path.join(os.path.dirname(__file__), 'js')
    #TEMPLATES = os.path.join(os.path.dirname(__file__), 'templates')

    def __init__(self, hash_vars, title = "report", data_from_files = False, compress = True, type_index = "contents_list", fig_prefix=""):
        self.all_report = ""
        self.title = title
        self.hash_vars = hash_vars
        self.data_from_files = data_from_files
        self.fig_prefix = fig_prefix
        self.count_objects = 0
        self.figures = {}
        self.tables = {}
        self.compress = compress
        self.type_index = type_index
        self.features = { 
            'mermaid': False, 'dt_tables': False, 'pdfHtml5': False, 'canvasXpress': False, 'pako': False, 'plotly': False,
            'cytoscape': False, 'pyvis': False, 'elgrapho': False, 'sigma': False, 'sigma2': False, 'sigma4': False 
        }
        self.js_libraries = []
        self.css_files = []
        self.js_cdn = []
        self.css_cdn = []
        self.custom_css_js = {'js': {'file': [], 'cdn': []}, 'css': {'file': [], 'cdn': []}}
        self.dynamic_js = [] # Chunks of js code that are generated in template rendering
        self.headers = []
        self.header_index = False
        self.internal_templates = {}
        self.list_templates()

    ###################################################################################
    # RENDER TEMPLATE METHODS
    ###################################################################################

    def add_js_files(self, files):
        self.custom_css_js['js']['file'].extend(files)

    def add_css_files(self, files):
        self.custom_css_js['css']['file'].extend(files)

    def add_js_cdn(self, cdns):
        self.custom_css_js['js']['cdn'].extend(cdns)

    def add_css_cdn(self, cdns):
        self.custom_css_js['css']['cdn'].extend(cdns)

    def merge_custom_cdn(self):
        self.js_cdn.extend(self.custom_css_js['js']['cdn'])
        self.css_cdn.extend(self.custom_css_js['css']['cdn'])

    def merge_custom_files(self):
        self.js_libraries.extend(self.custom_css_js['js']['file'])
        self.css_files.extend(self.custom_css_js['css']['file'])

    def get_css_cdn(self, css_cdn):
        string = []
        for cc in css_cdn:
            if re.search("^http", cc): # CAnonical form of css CDN loading
                string.append(f"<link rel=\"stylesheet\" type=\"text/css\" href=\"{cc}\"/>")
            else: # Other sintaxis, inject line as is
                string.append(cc)
        return  "\n".join(string)+"\n"

    def get_js_cdn(self, js_cdn):
        string = []
        for jc in js_cdn:
            if re.search("^http", jc): # CAnonical form of js CDN loading
                string.append(f"<script type=\"text/javascript\" src=\"{jc}\"></script>")
            else: # Other sintaxis, inject line as is
                string.append(jc)
        return  "\n".join(string)+"\n"

    def build(self, template, build_options = {}):
        templ = Template(template)
        renderered_template = templ.render(plotter=self, build_options=build_options)
        self.all_report += "<HTML>\n"
        self.make_head()
        self.build_body(renderered_template)
        self.all_report += "\n</HTML>"

    def add_dynamic_js(self, dynamic_js):
        string_chunks = "\n".join(dynamic_js)
        return f"<script>\n{string_chunks}\n</script>\n"

    def load_js_libraries(self, js_libraries):
        loaded_libraries = []
        for js_lib in js_libraries:
            if os.path.exists(js_lib): # External file not provided by py_report_html
                file = js_lib
            else: # File provided by py_report_html
                file = str(files(Py_report_html.JS_FOLDER).joinpath(js_lib))
            with open(file, 'rb') as f:
                loaded_libraries.append(base64.b64encode(f.read()).decode('UTF-8'))
        return loaded_libraries

    def load_css(self, css_files):
        loaded_css = []
        for css_lib in css_files:
            if os.path.exists(css_lib): # External file not provided by py_report_html
                file = css_lib
            else: # File provided by py_report_html
                file = str(files(Py_report_html.JS_FOLDER).joinpath(css_lib))
            with open(file, 'r') as f:
                loaded_css.append(f.read())
        return loaded_css

    def make_head(self):
        self.all_report += self.get_head_meta(self.title)

        # CDN LOAD
        css_cdn, js_cdn = self.get_3rd_party_cdn(self.features)
        self.css_cdn.extend(css_cdn)
        self.js_cdn.extend(js_cdn)
        self.merge_custom_cdn()
        self.all_report += self.get_css_cdn(self.css_cdn)
        self.all_report += self.get_js_cdn(self.js_cdn)

        # JS AND CSS FILE LOAD
        css_files, js_libraries = self.get_local_jsNcss_files(self.features)
        self.css_files.extend(css_files)
        self.js_libraries.extend(js_libraries)
        self.merge_custom_files()

        for css in self.load_css(self.css_files):
            self.all_report += (f"<style type=\"text/css\">\n{css}\n</style>\n\n")

        for lib in self.load_js_libraries(self.js_libraries):
            self.all_report += f"<script src=\"data:application/javascript;base64,{lib}\" type=\"application/javascript\"></script>\n\n"
        
        self.all_report += self.add_dynamic_js(self.dynamic_js)
        self.all_report +=  "</head>\n"

    def get_head_meta(self, title):
        meta = (
            f"\t<title>{title}</title>\n"
            "<head>\n"
            "<meta charset=\"utf-8\">\n"
            "<meta http-equiv=\"CACHE-CONTROL\" CONTENT=\"NO-CACHE\">\n"
            "<meta http-equiv=\"Content-Type\" content=\"text/html; charset=utf-8\" />\n"
            "<meta http-equiv=\"Content-Language\" content=\"en-us\" />\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, shrink-to-fit=no\">\n\n"
        )
        return meta
        
    def get_3rd_party_cdn(self, features):
        css_cdn = []
        js_cdn = []
        #UPDATED: Now bootstrap is loaded by default
        css_cdn.append('https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/dist/css/bootstrap.min.css')
        #self.css_cdn.append('https://cdn.jsdelivr.net/npm/bootstrap@5.0.0-beta3/dist/css/bootstrap.min.css')
        js_cdn.extend(["https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/dist/js/bootstrap.bundle.min.js",
                            "https://code.jquery.com/jquery-3.7.1.js"])

        if features.get('dt_tables'): # CDN load, this library is difficult to embed in html file
            css_cdn.extend([
                'https://cdn.datatables.net/2.0.5/css/dataTables.dataTables.min.css',
                'https://cdn.datatables.net/buttons/3.0.2/css/buttons.dataTables.min.css'
            ])
            js_cdn.extend([
                'https://cdn.datatables.net/2.0.5/js/dataTables.min.js',
                'https://cdn.datatables.net/buttons/3.0.2/js/dataTables.buttons.min.js',
                #'https://cdn.datatables.net/buttons/3.0.2/js/buttons.dataTables.js',
                'https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js',
                'https://cdn.datatables.net/buttons/3.0.2/js/buttons.html5.min.js',
            ])
            if features.get('pdfHtml5'):
                js_cdn.extend([
                    'https://cdnjs.cloudflare.com/ajax/libs/pdfmake/0.1.20/pdfmake.js',
                    'https://cdnjs.cloudflare.com/ajax/libs/pdfmake/0.1.20/vfs_fonts.js'
                ])

        if features.get('mermaid'): #https://icones.js.org/ for more icons.
            icons_packs = [['med', 'https://unpkg.com/@iconify-json/medical-icon@1.2.0/icons.json'],
                           ['cov', 'https://cdn.jsdelivr.net/npm/@iconify-json/covid/icons.json'],
                           ['hea', 'https://cdn.jsdelivr.net/npm/@iconify-json/healthicons/icons.json'],
                           ['aca', 'https://cdn.jsdelivr.net/npm/@iconify-json/academicons/icons.json'],
                           ['fas', 'https://cdn.jsdelivr.net/npm/@iconify-json/fa6-solid/icons.json'],
                           ['luc', 'https://cdn.jsdelivr.net/npm/@iconify-json/lucide/icons.json']]
            
            load_string = "mermaid.registerIconPacks([" + ",".join([f"{{ name: '{name}', loader: () => fetch('{file}').then((res) => res.json())}}" for name, file in icons_packs]) + "]);"
            js_cdn.append(f"<script type=\"module\"> import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs'; {load_string};</script>")

        if features.get('sigma'): # sigma CDN load is HUGE so we read it from file
            with open(self.get_internal_template('sigma_cdn.txt'), 'r') as f:
                js_cdn.extend(f.readlines())
        
        if features.get('pyvis'): 
            js_cdn.append("https://cdnjs.cloudflare.com/ajax/libs/vis-network/10.1.2/dist/vis-network.min.js")
            css_cdn.append("https://cdnjs.cloudflare.com/ajax/libs/vis-network/10.1.2/dist/dist/vis-network.min.css")

        if features.get('plotly'): js_cdn.append("https://cdn.plot.ly/plotly-3.0.1.min.js")

        return css_cdn, js_cdn

    def get_local_jsNcss_files(self, features):
        css_files = []
        js_libraries = []
        js_libraries.append('py_report_html.js') # CUSTOM JAVASCRIPT CREATED BY py_report_html AUTHORS!!!!
        css_files.append('py_report_html.css') # CUSTOM CSS CREATED BY py_report_html AUTHORS!!!!

        if features.get('pako'): js_libraries.append('pako.min.js')
        if features.get('cytoscape'): js_libraries.append('cytoscape.min.js')
        if features.get('elgrapho'): js_libraries.append('ElGrapho.min.js')
        if features.get('pyvis'): js_libraries.append('PyvisUtils.js')

        if features.get('canvasXpress'):
            js_libraries.append('canvasXpress.min.js')
            css_files.append('canvasXpress.css')

        if features.get('sigma2'):
            js_libraries.append("graphology.min.js")
            js_libraries.append("graphology-library.min.js")
            js_libraries.append("sigma.min.js")

        if features.get('sigma4'):
            js_libraries.append("graphology.min.js")
            js_libraries.append("graphology-library.min.js")
            js_libraries.append("sigma4.min.js")

        return css_files, js_libraries

    def get_local_report(self, string, features = {}, title= 'report', dynamic_js = []):
        features['pako'] = True # add de JS compresion library by default
        local_report = "<HTML>\n"
        local_report += self.get_head_meta(title)
        css_cdn, js_cdn = self.get_3rd_party_cdn(features)
        local_report += self.get_css_cdn(css_cdn)
        local_report += self.get_js_cdn(js_cdn)

        css_files, js_libraries = self.get_local_jsNcss_files(features)
        for css in self.load_css(css_files):
            local_report += (f"<style type=\"text/css\">\n{css}\n</style>\n\n")

        for lib in self.load_js_libraries(js_libraries):
            local_report += f"<script src=\"data:application/javascript;base64,{lib}\" type=\"application/javascript\"></script>\n\n"
        
        local_report += self.add_dynamic_js(dynamic_js)
        local_report +=  "</head>\n"        
        local_report += f"<body>\n{string}\n</body>\n"
        local_report += "\n</HTML>"
        return local_report


    def build_body(self, template):
        self.all_report += f"<body>\n{self.create_header_index()}\n{template}\n</body>\n"

    def get_report(self): #return all html string
        templ = Template(self.all_report)
        return templ.render(plotter=self)

    def renderize_child_template(self, template_file, **kwargs):
        templ = Template(filename=template_file)
        content = templ.render(plotter=self, **kwargs)
        return content

    def list_templates(self):
        for p in glob.glob(str(files(Py_report_html.TEMPLATES).joinpath('*'))):
            self.internal_templates[os.path.basename(p)] = p
        for extra_path in Py_report_html.additional_templates:
            for p in glob.glob(os.path.join(extra_path, '*')):
                self.internal_templates[os.path.basename(p)] = p

    def get_internal_template(self, template_name):
        return self.internal_templates[template_name]

    def write(self, file):
        with open(file, 'w') as f: f.write(self.get_report())

    def return_report(self):
        return self.get_report()        

    def compress_data(self, data):
        json_data = json.dumps(data)
        if self.compress:
            compressed_data = base64.b64encode(zlib.compress(json_data.encode('UTF-8'))).decode('UTF-8')
        else:
            compressed_data = json_data
        return compressed_data

    def decompress_code(self, data):
        if self.compress:
            self.features['pako'] = True
            string = "JSON.parse(pako.inflate(atob(\"" + data + "\"), { to: 'string' }))"
        else:
            string =  data
        return string

    ###################################################################################
    # REPORT SYNTAX METHODS
    ###################################################################################
    def transform_names_to_idx(self, options, slotname):
        ids = options['id']
        source_table = self.hash_vars[ids]
        list_to_convert = [str(value) for value in options[slotname]]

        if slotname in ['fields', 'smp_attr']:
            reference = source_table[0]

        if slotname in ['var_attr']:
            rownames_col = 0 if not options.get("fields") else options["fields"][0]
            reference = [row[rownames_col] for row in source_table]      
        
        converted = CmdTabs.get_name_to_index_equivalences(list_to_convert, reference, idx_offset=0)
        options[slotname] = [int(value) for value in converted]

    #-------------------------------------------------------------------------------------
    # DATA MANIPULATION METHODS
    #-------------------------------------------------------------------------------------  
    def get_data(self, options):
        for slotname in ['fields', 'smp_attr', 'var_attr']:
            if options.get(slotname): self.transform_names_to_idx(options, slotname) 

        if options.get('sanity_check'): self.check_dimensions(self.hash_vars[options['id']])
        data, smp_attr, var_attr = self.extract_data(options)
        if len(data) > 0:
            if self.data_from_files: # If data on container is loaded using html_report as lib, we don't care about data format
                                # if data comes from files and is loaded as strings. We need to format correctly the data.
                rows = len(data)
                cols = len(data[0])
                text = options.get('text')
                if options.get('prefill'): 
                    self.fill(data, options['prefill'])
                if text == None or not text: #TODO: ask Pedro about the text option
                    for r in range(rows):
                        for c in range(cols):
                            if r == 0 and options['header']: continue 
                            if c == 0 and options['row_names']: continue 
                            data[r][c] = float(data[r][c])

            self.add_header_row_names(data, options)

            # Renaming samples and variables if user specified
            if options.get("renamed_samples") and len(options['renamed_samples']) > 0:
                if len(options['renamed_samples']) == len(data[0]):
                    data[0] = options['renamed_samples']
                else:
                    raise Exception("The number of given sample names is not equal to the number of samples in the data")
            if options.get("renamed_variables") and len(options['renamed_variables']) > 0:
                if len(options['renamed_variables']) == len(data):
                    for i, row in enumerate(data): row[0] = options['renamed_variables'][i]
                else:
                    raise Exception("The number of given variable names is not equal to the number of variables in the data")

            if options['transpose']:
                data = list(map(list, zip(*data))) # Transposing data (rows become columns and viceversa)
                smp_attr_bkp = smp_attr
                smp_attr = var_attr
                var_attr = smp_attr_bkp
        return data, smp_attr, var_attr

    def add_header_row_names(self, data, options):
        if options['add_header_row_names']: # This check if html object needs a default header/row_names or not
            if not options['header']:
                data.insert(0, [f'var{n}' for n in range(len(data[0]))])
            if not options['row_names']:
                for i, row in enumerate(data): row.insert(0, f'smp{i}') 

    #TODO: we have to check about this functionallity. Still needed to test
    def merge_tables(self, options):
        data = []
        fields = options['fields']
        ids = options['id']
        ids = ids.split(',')
        if type(fields) is str: fields = [ [int(n) for n in data_fields.split(',') ] for data_fields in fields.split(';') ] # String syntax
        for n,id in enumerate(ids):
            data_file = self.extract_fields(id, fields[n])
            if len(data) == 0:
                data.extend(data_file)
            else:
                for n, row in enumerate(data):
                    data[n] = row + data_file[n]
        return data

    def extract_data(self, options):
        data = []
        smp_attr = None
        var_attr = None
        ids = options['id']
        if type(ids) is str and ',' in ids: ids = ids.split(',')  # String syntax
        fields = options['fields']
        get_table_meth = options.get('get_table_meth')
        if type(ids) is list:
            data = self.merge_tables(options) #TODO: we have to check about this functionallity
        else:
            source_table = self.hash_vars[ids]
            if get_table_meth != None: source_table = get_table_meth(source_table) # Source_table isn't a table is a custom object so we need a method to build the table

            smp_attr = self.get_table_attr(source_table, options, 'smp_attr', 'var_attr')
            var_attr = self.get_table_attr(source_table, options, 'var_attr', 'smp_attr')
            data = self.extract_fields(source_table, options.get('fields'), del_fields = options.get('smp_attr'), del_rows = options.get('var_attr'))
        return data, smp_attr, var_attr

    def get_table_attr(self, source_table, options, main_attr, supp_attr):
        if main_attr == 'smp_attr':
            extract_method = self.extract_fields
            aggregated = True
        elif main_attr == 'var_attr':
            extract_method = self.extract_rows
            aggregated = False
        attrs = []
        if main_attr in options and len(options[main_attr]) > 0:
            if supp_attr in options and len(options[supp_attr]) > 0:
                attrs = self.process_attributes(extract_method(source_table, options[main_attr]),
                    options[supp_attr], aggregated = aggregated)
            else:
                for idx in options[main_attr]:
                    attr = extract_method(source_table, [idx])
                    attrs.append([item for sublist in attr for item in sublist])
        return attrs

    def extract_fields(self, table, fields, del_fields = [], del_rows = []):
        data = []
        for i, row in enumerate(table):
            if del_rows != None and i in del_rows: continue 
            if len(fields) == 0:
                row = copy.deepcopy(row) # Copy generates a array copy that avoids to modify original objects on data manipulation creating graphs
                if del_fields != None: 
                    row = self.select_complementary_items(row, del_fields)
                data.append(row)
            else:
                data.append([ row[field] for field in fields ]) # new list with extracted fields
        return data

    def select_complementary_items(self, list2del, indexes):
        returned_list = copy.deepcopy(list2del)
        indexes.sort(reverse=True)
        for j in indexes: returned_list.pop(j)
        return returned_list        

    def extract_rows(self, table, rows):
        data = [ table[field] for field in rows ]
        return data

    def process_attributes(self, attribs, delete_items, aggregated = False):
        parsed_attr = []
        if aggregated:
            if delete_items != None and len(delete_items) > 0:
                indexes = [1] * len(delete_items)
                attribs = self.select_complementary_items(attribs, indexes)
            for i in range(len(attribs[0])):
                parsed_attr.append([ at[i] for at in attribs ])
        else:
            for attrib in attribs:
                if delete_items != None and len(delete_items) > 0:
                    indexes = range(1, len(delete_items) +1)
                    attrib = self.select_complementary_items(attrib, list(indexes))
                parsed_attr.append(attrib)
        return parsed_attr

    def apply_data_processing_func_if_defined(self, options, data_array):
        if options.get('func') != None: options['func'](data_array, *options['func_args'], **options['func_kwargs'])

    #---------------------------------------------------------------------------------------------
    # TABLE METHODS
    #-------------------------------------------------------------------------------------
    def table(self, **user_options): # https://treyhunner.com/2018/04/keyword-arguments-in-python/#Capturing_arbitrary_keyword_arguments
        options = {
            'id': None,
            'header': False,
            'row_names': False,
            'add_header_row_names': False,
            'transpose': False,
            'fields': [],
            'smp_attr': [],
            'var_attr': [],           
            'border': 1,
            'cell_align': [],
            'attrib': {},
            'func': None,
            'func_args': [],
            'func_kwargs': {},              
            'renamed_samples': [],
            'renamed_variables': [],
            'custom_buttons': ['copyHtml5', 'excelHtml5', 'csvHtml5'],
            'filt_cols': [],
            'filt_col_names': [],
            'prefill': None,
        }
        options.update(user_options)
        
        table_attr = self.prepare_table_attribs(options['attrib'])
        array_data, _, _ = self.get_data(options)
        self.apply_data_processing_func_if_defined(options, array_data)
        rowspan, colspan = self.get_col_n_row_span(array_data)
        table_id = f'{self.fig_prefix}table_{self.count_objects}'

        features = {}
        dynamic_js = []
        if options.get('styled') == 'dt': 
            if not options["header"]: raise Exception("Tables styled as datatables need to have a header to be properly displayed")    

            embedded_buttons = ','.join([f"'{button}'" for button in options['custom_buttons']])
            if 'pdfHtml5' in options['custom_buttons']: features['pdfHtml5'] = True

            features['dt_tables'] = True
            numeric_filtering = ""
            if len(options['filt_cols']) > 0:
                numeric_filtering = f"            const table_{table_id} = new DataTable('#{table_id}');\n"
                for field in options['filt_cols']:
                  field_tag = f"{table_id}_{field}"
                  num_filt = (
                  f"            const minEl_{field_tag} = document.querySelector('#min_{field_tag}');\n"
                  f"            const maxEl_{field_tag} = document.querySelector('#max_{field_tag}');\n"
                  f"            $.fn.dataTable.ext.search.push(function( settings, data, dataIndex ) {{\n"
                  f"              if ( settings.nTable.id !== '{table_id}'){{return true;}}\n" #apply filtering only to current table, this filterin is global
                  f"              var min = parseFloat(minEl_{field_tag}.value);\n"
                  f"              var max = parseFloat(maxEl_{field_tag}.value);\n"
                  f"              var column = parseFloat(data[{field}]) || 0;\n" # use data for the age column
                  f"              if (\n"
                  f"                (isNaN(min) && isNaN(max)) ||\n"
                  f"                (isNaN(min) && column <= max) ||\n"
                  f"                (min <= column && isNaN(max)) ||\n"
                  f"                (min <= column && column <= max)\n"
                  f"              ) {{\n"
                  f"                return true;\n"
                  f"              }}\n"
                  f"              return false;\n"
                  f"            }});\n"
                  f"            minEl_{field_tag}.addEventListener('input', function () {{\n" # Changes to the inputs will trigger a redraw to update the table
                  f"              table_{table_id}.draw();\n"
                  f"            }});\n"
                  f"            maxEl_{field_tag}.addEventListener('input', function () {{\n"
                  f"              table_{table_id}.draw();\n"
                  f"            }});\n"
                  )
                  numeric_filtering = numeric_filtering + num_filt

            dynamic_js_string = "".join(
                [f"        $(document).ready(function () {{\n",
                f"            $('#{table_id}').DataTable({{ dom:'Bfrtip', buttons: [{embedded_buttons}], order: [] }});\n",
                numeric_filtering,
                f"        }});\n"]
            )

            dynamic_js.append(dynamic_js_string) 
    

        html_string = self.renderize_child_template(self.get_internal_template('table.txt'), 
            options=options, array_data=array_data, table_id= table_id, table_attr=table_attr, rowspan = rowspan, colspan=colspan)
        if options.get('lazy_load') == True:
            local_report = self.get_local_report(html_string, features=features, dynamic_js = dynamic_js)
            width = options.get('width')
            heigth = options.get('heigth')
            html_string = self.embed_html(local_report, string = True, html_attribs= 'loading="lazy"', width=width, height=heigth )
        else:
            self.dynamic_js.extend(dynamic_js)
            self.features.update(features)
        self.count_objects += 1
        return html_string
    
    def prepare_table_attribs(self, attribs):
        attribs_string = ''
        if len(attribs) > 0:
            for attrib, value in attribs.items():
                attribs_string = f"{attrib}= \"{value}\" " + attribs_string
        return attribs_string

    def get_col_n_row_span(self, table):
        colspan = []
        rowspan = []
        last_row = 0
        for r, row in enumerate(table):
            rowspan.append([1] * len(row))
            colspan.append([1] * len(row))
            last_col = 0
            for c, col in enumerate(row):
                if col == 'colspan':
                    colspan[r][last_col] += 1
                else:
                    last_col = c
                if col == 'rowspan':
                    rowspan[last_row][c] += 1
                else:
                    last_row = r
        return rowspan, colspan

    def get_cell_align(self, align_vector, position):
        cell_align = '' 
        if len(align_vector) > 0: 
            align = align_vector[position]
            cell_align = f"align=\"{align}\""
        return cell_align

    def get_span(self, colspan, rowspan, row, col):
        span = []
        colspan_value = colspan[row][col]
        rowspan_value = rowspan[row][col]
        if colspan_value > 1: span.append(f"colspan=\"{colspan_value}\"")
        if rowspan_value > 1: span.append(f"rowspan=\"{rowspan_value}\"")
        return ' '.join(span)

    #-------------------------------------------------------------------------------------
    # CANVASXPRESS METHODS
    #-------------------------------------------------------------------------------------

    # Support methods
    #-------------------------------------------------------------------------------------
    def get_data_for_plot(self, options):
        values = None
        smp_attr = None
        var_attr = None
        samples = None
        variables = None

        data_array, smp_attr, var_attr = self.get_data(options)
        if len(data_array) > 0:  
            self.apply_data_processing_func_if_defined(options, data_array)
            if data_array == None: raise Exception(f"ID {options['id']} has no data") 
            samples = data_array.pop(0)
            samples.pop(0) # We obtain sample names with first pop, the second remove vars title
            if len(data_array) > 0:
                variables = [ row.pop(0) for row in data_array ]
                values = data_array

        return values, smp_attr, var_attr, samples, variables


    def inject_attributes(self, data_structure, options, slot):
        attributes = {}
        attributes_options = {"x": "inject_smp_attr", "z": "inject_var_attr"}
        chosen_option = options.get(attributes_options[slot])
        if chosen_option != None:
            data_structure[slot].update(chosen_option)


    def tree_from_file(self, file):
        string_tree = []
        with open(file) as f:
            string_tree = f.read().replace("\n", "")
        return string_tree


    def set_tree(self, options, config):
        if os.path.exists(options["tree"]):
            tree = self.tree_from_file(options["tree"])
        else:
            tree = options["tree"]
            
        if options["treeBy"] in ['s', 'samples']:
            config['smpDendrogramNewick'] = tree
            #config['samplesClustered'] = True #It seems it is not needed with custom dendrograms, just when you want to use CanvasXpress default dendrogram 
            config['smpDendrogramUseHeight'] = True
            config['smpDendrogramHang'] = False
        elif options["treeBy"] in ['v', 'variables']:
            config['varDendrogramNewick'] = tree
            #config['variablesClustered'] = True #It seems it is not needed with custom dendrograms, just when you want to use CanvasXpress default dendrogram 
            config['varDendrogramUseHeight'] = True
            config['varDendrogramHang'] = False
        elif options["treeBy"] in ['b', 'both']:
            config['varDendrogramNewick'] = tree
            config['smpDendrogramNewick'] = tree
            config['varDendrogramUseHeight'] = True
            config['smpDendrogramUseHeight'] = True
            config['varDendrogramHang'] = False
            config['smpDendrogramHang'] = False          

    def canvasXpress_main(self, user_options):
        # Handle arguments
        #------------------------------------------
        options = {
            'sanity_check': False,
            'id': None,
            'func': None,
            'func_args': [],
            'func_kwargs': {},
            'config_chart': None,
            'fields': [],
            'smp_attr': [],
            'var_attr': [],
            'segregate': {},
            'show_factors': [],
            'responsive': False,
            'height': '600px',
            'width': '600px',
            'header': False,
            'row_names': False,
            'add_header_row_names': True,
            'transpose': True,
            'x_label': 'x_axis',
            'title': 'Title',
            'config': {},
            'after_render': [],
            'treeBy': 's',
            'renamed_samples': [],
            'renamed_variables': [],
            'alpha': 1,
            'theme': 'cx2',
            #'color_scheme': 'CanvasXpress',
            'prefill': None
        }
        options.update(user_options)
        config = {
            'toolbarType' : 'under',
            'xAxisTitle' : options['x_label'],
            'title' : options['title'],
            "objectColorTransparency": options["alpha"],
            "theme": options["theme"],
            #"colorScheme": options["color_scheme"]
        }
        if  options.get('tree') != None : self.set_tree(options, config)

        config.update(self.segregate_data(options['segregate']))
        config.update(options['config'])


        dynamic_js = []
        features = {}
        # Data manipulation
        #------------------------------------------

        values, smp_attr, var_attr, samples, variables = self.get_data_for_plot(options)
        if values == None: return f"<div width=\"{options['width']}\" height=\"{options['height']}\" > <p>NO DATA<p></div>"
        object_id = f"{self.fig_prefix}obj_{self.count_objects}_"

        x = {}
        z = {}
        if var_attr != None and len(var_attr) > 0: self.add_canvas_attr(x, var_attr)
        if smp_attr != None and len(smp_attr) > 0: self.add_canvas_attr(z, smp_attr)
        # Build JSON objects and Javascript code
        #-----------------------------------------------
        self.count_objects += 1
        data_structure = {
            'y' : {
                'vars' : variables,
                'smps' : samples,
                'data' : values
            },
            'x' : x,
            'z' : z
        }
        options['config_chart'](options, config, data_structure, object_id) # apply custom chart method to configure plot
        self.inject_attributes(data_structure, options, slot="x")
        self.inject_attributes(data_structure, options, slot="z") 

        events = False  #Possible future use for events for CanvasXpress, currently not used
        info = False   #Possible future use for info for CanvasXpress, currently not used
        afterRender = options['after_render']        
        
        extracode = self.initialize_extracode(options)
        if options.get('group_samples') != None: extracode += f"C{object_id}.groupSamples({options['group_samples']})\n"
  
        # add javascript for CanvasXpress object
        features['canvasXpress'] = True
        plot_data = ( 
            f"var data = {self.decompress_code(self.compress_data(data_structure))};"
            f"var conf = {json.dumps(config)};"
            f"var events = {json.dumps(events)};"
            f"var info = {json.dumps(info)};"
            f"var afterRender = {json.dumps(afterRender)};"
            f"var C{object_id} = new CanvasXpress(\"{object_id}\", data, conf, events, info, afterRender);\n{extracode}\n")

        dynamic_js.append((f"        $(document).ready(function () {{\n"
            f"            {plot_data}"
            f"        }});\n"))

        # generate HTML for CanvasXpress object
        responsive = ''
        if options['responsive']: responsive = "data-responsive='true'" 
        html = f"<canvas  id=\"{object_id}\" width=\"{options['width']}\" height=\"{options['height']}\" data-aspectRatio='1:1' {responsive}></canvas>"

        if options.get('lazy_load') == True:
            local_report = self.get_local_report(html, features=features, dynamic_js = dynamic_js)
            width = re.sub('px', '', options['width'])
            heigth = re.sub('px', '', options['height'])
            html = self.embed_html(local_report, string = True, html_attribs= 'loading="lazy"', width=width, height=heigth )
        else:
            self.dynamic_js.extend(dynamic_js)
            self.features.update(features)

        return html
    
    def static_plot_main(self, **user_options):
        import pandas as pd
        import matplotlib.pyplot as plt
        import seaborn as sns
        import plotly.express as px
        import plotly.graph_objects as go
        # Handle arguments
        #------------------------------------------
        options = {
            'id': None,
            'func': None,
            'func_args': [],
            'func_kwargs': {},            
            'plotting_function': None,
            'plotting_args': [],
            'plotting_kwargs': {},
            'config_chart': None,
            'fields': [],
            'smp_attr': [],
            'var_attr': [],
            'segregate': [],
            'show_factors': [],
            'header': False,    
            'row_names': False,
            'add_header_row_names': True,
            'transpose': False,
            'height': 600,
            'width': 600,
            'matplot_height': 6,
            'matplot_width': 6,
            'units': 'pixels' or ["pixels", "inches", "cm"],
            'dpi': 100,
            'dynamic_units_calc': True,
            'whole': False,
            'raw': False,
            'theme': 'ggplot',
            'tight': False,
            'img_properties': None,
            'rezisable': False,
            'dynamic': False,
            'x_label': None,
            'y_label': None,
            'prefill': None,
            'config': {},
            'args': [],
            'kwargs': {},
        }
        options.update(user_options)

        deprecated_opt_args = {'args': 'plotting_args', 'kwargs': 'plotting_kwargs'}
        self.replace_deprecated_args(options, deprecated_opt_args)

        if options['dynamic_units_calc']:
            matplot_height, matplot_width, inches_to_pixels_factor = self.get_matplotlib_units(options['units'], options["height"], options["width"], options["dpi"])
            if options.get('img_properties') == None: 
                options['img_properties'] = f"width=\'{int(inches_to_pixels_factor*matplot_width)}px\' height=\'{int(inches_to_pixels_factor*matplot_height)}px\'"
        else:
            matplot_height = options['matplot_height']
            matplot_width = options['matplot_width']
            if options.get('img_properties') == None:
                options['img_properties'] = f' width=\"{options["width"]}\" height=\"{options["height"]}\" '
        
        # Data manipulation
        #------------------------------------------
        if options['raw'] == False:
            values, smp_attr, var_attr, samples, variables = self.get_data_for_plot(options)
            if values == None: return f"<div width=\"{options['width']}\" height=\"{options['height']}\" > <p>NO DATA<p></div>"
            
            dataframe = pd.DataFrame(values, columns = samples, index = variables)
            for attr in smp_attr:
                dataframe[attr[0]] = attr[1:]

            if options.get('melt') != None:
                melt_columns, new_column_names = options['melt']
                factor_column, values_column = new_column_names
                dataframe = pd.melt(dataframe, id_vars = [column for column in dataframe.columns if column not in melt_columns], 
                                                value_vars=melt_columns, var_name=factor_column, value_name=values_column) 
                
        else: 
            dataframe = self.hash_vars[options['id']]

        object_id = f"obj_{self.count_objects}_"
        self.count_objects += 1

        plotters = {"sns": sns, "plt": plt, "px": px, "go": go}
        plt.style.use(options["theme"])

        if not options["dynamic"]:
            fig, ax = plt.subplots( figsize=(matplot_width, matplot_height), dpi = options['dpi'])

            if options['plotting_function'] != None:               
                if options["whole"] == True:
                    values = dataframe if options["raw"] == True else pd.DataFrame(values, columns = samples, index = variables)
                    ax = options['plotting_function'](values, plotters, *options['plotting_args'], **options['plotting_kwargs'])
                else:
                    ax = options['plotting_function'](dataframe, plotters, *options['plotting_args'], **options['plotting_kwargs'])
            else:
                return f"<div width=\"{options['width']}\" height=\"{options['height']}\" > <p>NO PLOTTING FUNCTION<p></div>"
            
            if options.get("title"): plt.title(options['title'])
            if options["x_label"] != None: plt.xlabel(options['x_label'])
            if options["y_label"] != None: plt.ylabel(options['y_label'])
            if options['tight']: fig.tight_layout()
            
            plt.show()
            tmpfile = BytesIO()
            plt.savefig(tmpfile, format='png', dpi=options["dpi"])
            encoded = base64.b64encode(tmpfile.getvalue()).decode('utf-8')
            size_in = "css" if options['dynamic_units_calc'] else "html"
            html = self.embed_img(tmpfile, img_attribs=f"id=\'{object_id}\' {options['img_properties']}", bytesIO=True, rezisable=options["rezisable"], size_in=size_in)
            plt.close('all')
        else:
            self.features['plotly'] = True
            fig = options['plotting_function'](dataframe, plotters)
            html = fig.to_html(full_html=False, include_plotlyjs=False, config=options['config'])
        return html

    def initialize_extracode(self, options):
        extcode = options.get('extracode')
        if extcode == None:
            extracode =""
        else:
            extracode = f"{extcode}"
        return extracode +"\n"

    def add_canvas_attr(self, hash_attr, attr2add):
        for attrs in attr2add:
            attr_name = attrs.pop(0)
            hash_attr[attr_name] = attrs

    def segregate_data(self, segregate):
        segg_config = {}
        val2conf_dict = {"var": "segregateVariablesBy", "smp": "segregateSamplesBy"}
        for data_type, names in segregate.items():
            segg_config[val2conf_dict[data_type]] = names
        return segg_config

    def reshape_to_wide(self, samples, variables, x, z, values, var_idx="Factor", 
        attr_smp_idxs=[], attr_var_idxs=[]):
        pairs = {}
        sample_attributes = {}
        var_attributes = {}
        for idx, value in enumerate(values[0]):
            if not pairs.get(samples[idx]):
                pairs[samples[idx]] = {}
            pairs[samples[idx]][x[var_idx][idx]] = value
        values_new, samples_new, variables_new = pxc.to_wmatrix_rectangular(pairs)
        if attr_smp_idxs:
            for smp_attr_name in attr_smp_idxs:
                sample2smpattr = pxc.list2dic(list(zip(samples, x[smp_attr_name])))
                sample_attributes[smp_attr_name] = [ sample2smpattr[sample] for sample in samples_new ]
        if attr_var_idxs:
            for var_attr_name in attr_var_idxs:
                variables2varattr = pxc.list2dic(list(zip(x[var_idx], x[var_attr_name])))
                var_attributes[var_attr_name] = [ variables2varattr[variable] for variable in variables_new ]
        values_new = values_new.tolist()
        values.clear()
        values.extend(values_new)
        samples.clear()
        samples.extend(samples_new)
        variables.clear()
        variables.extend(variables_new)
        x.clear()
        x.update(sample_attributes)
        z.clear()
        z.update(var_attributes)

    def reshape_to_long(self, samples, variables, x, z, values, var_idx="Factor", smp_idx="Sample",
        attr_smp_idxs=[], attr_var_idxs=[]):
        # TODO: use the matrix 2 pairs from pxc
        sample_names_copy = samples.copy()
        for n in range(len(variables) -1 ):
            samples.extend([ f"{sample_name}_{n}" for sample_name in sample_names_copy ])
        
        for attr_smp_idx in attr_smp_idxs:
            current_annotations = x[attr_smp_idx].copy()
            for times in range(len(variables) -1): 
                x[attr_smp_idx].extend(current_annotations)

        for attr_var_idx in attr_var_idxs:
            x[attr_var_idx] = z[attr_var_idx]
        z.clear()

        series_annot = []
        for var in variables:
            for times in sample_names_copy:
                series_annot.append(var)
        x[var_idx] = series_annot
        x[smp_idx] = sample_names_copy * len(variables)

        variables.clear()
        variables.append('vals')
        vals = [item for sublist in values for item in sublist]
        values.clear()
        values.append(vals)

    def assign_rgb(self, link_data):
        colors = {
            'red' : [255, 0, 0],
            'green' : [0, 255, 0],
            'black' : [0, 0, 0],
            'yellow' : [255, 255, 0],
            'blue' : [0, 0, 255],
            'gray' : [128, 128, 128],
            'orange' : [255, 165, 0],
            'cyan' : [0, 255, 255],
            'magenta' : [255, 0, 255]
        }
        for link in link_data:
            code = colors.get(link[0])
            if code != None:
                link[0] = f"rgb({(',').join([str(c) for c in code])})"
            else:
                raise Exception(f"Color link {link[0]} is not allowed. The allowed color names are: #{' '.join(colors.keys())}")
    
    # Chart methods
    #-------------------------------------------------------------------------------------
    def get_data_structure_vars(self, data_structure):
        samples = data_structure['y']['smps']; 
        variables = data_structure['y']['vars']
        values = data_structure['y']['data']
        x = data_structure['x']
        z = data_structure['z']
        return samples, variables, values, x, z


    def barplot(self, **user_options):
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Bar'
            if options.get("colorScale"):
                x[options['x_label']] = values[0]
                config["colorBy"] = options['x_label']
        default_options = { 'row_names': True, 'config_chart' : config_chart }
        default_options.update(user_options)
        html_string = self.canvasXpress_main(default_options)
        return html_string

    def line(self, **user_options):
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Line'
        default_options = { 'row_names': True, 'config_chart' : config_chart }
        default_options.update(user_options)
        html_string = self.canvasXpress_main(default_options)
        return html_string
    
    def barline(self, **user_options): #TODO: test this method
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'BarLine'
            if not config.get("lineType"): config["lineType"] = "spline"
            if options.get('xAxis') == None: 
                config['xAxis'] = [variables[n] for n in range(len(variables)//2)]
            else:
                config['xAxis'] = options['xAxis']       
            if options.get('xAxis2') == None: 
                config['xAxis2'] = [variables[n] for n in range(len(variables)//2, len(variables))]
            else:
                config['xAxis2'] = options['xAxis2']
        default_options = { 'row_names': True, 'config_chart' : config_chart }
        default_options.update(user_options)
        html_string = self.canvasXpress_main(default_options)
        return html_string
    
    def dotline(self, **user_options):
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'DotLine'
            if not config.get("lineType"): config["lineType"] = "spline"
            if options.get('xAxis') == None: 
                config['xAxis'] = [variables[n] for n in range(len(variables)//2)]
            else:
                config['xAxis'] = options['xAxis']       
            if options.get('xAxis2') == None: 
                config['xAxis2'] = [variables[n] for n in range(len(variables)//2, len(variables))]
            else:
                config['xAxis2'] = options['xAxis2']
        default_options = { 'row_names': True, 'config_chart' : config_chart }
        default_options.update(user_options)
        html_string = self.canvasXpress_main(default_options)
        return html_string
    
    def arealine(self, **user_options):
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'AreaLine'
            if not config.get("lineType"): config["lineType"] = "rect"
            config.update({"objectBorderColor":"false",
                            "objectColorTransparency":0.7})
            if options.get('xAxis') == None: 
                config['xAxis'] = [variables[n] for n in range(len(variables)//2)]
            else:
                config['xAxis'] = options['xAxis']       
            if options.get('xAxis2') == None: 
                config['xAxis2'] = [variables[n] for n in range(len(variables)//2, len(variables))]
            else:
                config['xAxis2'] = options['xAxis2']
        default_options = { 'row_names': True, 'config_chart' : config_chart }
        default_options.update(user_options)
        html_string = self.canvasXpress_main(default_options)
        return html_string
    
    def area(self, **user_options):
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config.update({'graphType': 'Area',
                            "lineType":"rect",
                            "objectBorderColor":"false",
                            "objectColorTransparency":0.7})
            
        default_options = { 'row_names': True, 'config_chart' : config_chart }
        default_options.update(user_options)
        html_string = self.canvasXpress_main(default_options)
        return html_string

    def stacked(self, **user_options):
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Stacked'
        default_options = { 'row_names': True, 'config_chart' : config_chart }
        default_options.update(user_options)
        html_string = self.canvasXpress_main(default_options)
        return html_string
    
    def stackedline(self, **user_options):
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'StackedLine'
            if not config.get("lineType"): config["lineType"] = "spline"
            if options.get('xAxis') == None: 
                config['xAxis'] = [variables[n] for n in range(len(variables)//2)]
            else:
                config['xAxis'] = options['xAxis']       
            if options.get('xAxis2') == None: 
                config['xAxis2'] = [variables[n] for n in range(len(variables)//2, len(variables))]
            else:
                config['xAxis2'] = options['xAxis2']
        default_options = { 'row_names': True, 'config_chart' : config_chart }
        default_options.update(user_options)
        html_string = self.canvasXpress_main(default_options)
        return html_string

    
    def sankey(self, **user_options):
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Sankey'
            config['graphOrientation'] = 'vertical'
            config['sankeySource'] = 'Source'
            config['sankeyTarget'] = 'Target'
            config['xAxis'] = ["Weight"]
        smp_attr = [2,3]
        if user_options.get('config') != None:
            if user_options['config'].get('colorBy') != None: smp_attr = [2,3,4]
        default_options = { 'row_names': True, 'config_chart' : config_chart, 'text': True, 'transpose': True, 'header': True, 'smp_attr': smp_attr }
        default_options.update(user_options)
        html_string = self.canvasXpress_main(default_options)
        return html_string
    
    def corplot(self, **user_options):
        default_options = { 'transpose': False, 'correlationAxis': 'samples' }
        default_options.update(user_options)
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Correlation'
            config['correlationAxis'] = default_options['correlationAxis']
        default_options['config_chart'] = config_chart
        html_string = self.canvasXpress_main(default_options)
        return html_string

    def pie(self, **user_options): 
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Pie'
            if len(samples) > 1:
                config['showPieGrid'] = True
                config['xAxis'] = samples 
                if config.get('layout') == None: config['layout'] = f"{math.ceil(len(samples)/2)}X2"
                if config.get('showPieSampleLabel') == None: config['showPieSampleLabel'] = True 
        default_options = { 'transpose' : False, 'config_chart' : config_chart }
        default_options.update(user_options)
        html_string = self.canvasXpress_main(default_options) 
        return html_string

    def scatter2D(self, **user_options):
        default_options = { 'row_names': False, 'transpose': False}
        default_options.update(user_options)
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Scatter2D'
            if options.get('xAxis') == None: 
                config['xAxis'] = [samples[0]]
            else:
                config['xAxis'] = options['xAxis']       
            if options.get('yAxis') == None: 
                config['yAxis'] = [samples[n] for n in range(1, len(samples))]
            else:
                config['yAxis'] = options['yAxis']
                
            if default_options.get('y_label') == None :
                config['yAxisTitle'] = 'y_axis'
            else:
                config['yAxisTitle'] = default_options['y_label']
            if options.get('regressionLine') == True:
                config["showRegressionFit"]= True
                config["showRegressionFullRange"]= True
                #options['extracode'] = f"C{object_id}.addRegressionLine();"
            
            if options.get('pointSize') != None:
                config['sizeBy'] = options['pointSize']
                sampleIndex = samples.index(options['pointSize'])
                #sampleIndex = variables.index(options['pointSize']) if options['transpose'] else samples.index(options['pointSize'])
                #samples.pop(sampleIndex)
                z[options['pointSize']] = [row[sampleIndex] for row in values]

            if options.get('colorScaleBy') != None:
                config['colorBy'] = options['colorScaleBy']
                sampleIndex = samples.index(options['colorScaleBy'])
                #sampleIndex = variables.index(options['colorScaleBy']) if options['transpose'] else samples.index(options['colorScaleBy'])
                #samples.pop(sampleIndex)
                z[options['colorScaleBy']] = [row[sampleIndex] for row in values]

            if options.get("add_densities") == True:
                config.update({
                    "hideHistogram":"false",
                    "histogramBins":20,
                    "histogramStat":"count",
                    "showFilledHistogramDensity":True,
                    "showHistogramDensity":True,
                    "showHistogramMedian":True,
                    "xAxisHistogramHeight":"150",
                    "xAxisHistogramShow":True,
                    "yAxisHistogramHeight":"150",
                    "yAxisHistogramShow":True})
                
        default_options['config_chart'] = config_chart
        html_string = self.canvasXpress_main(default_options)
        return html_string
    

    def scatter3D(self, **user_options):
        default_options = { 'row_names': False, 'transpose': False}
        default_options.update(user_options)
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Scatter3D'
            
            if options.get('xAxis') == None: 
                config['xAxis'] = [samples[0]]
            else:
                config['xAxis'] = options['xAxis']    

            if options.get('yAxis') == None: 
                config['yAxis'] = [samples[1]]
            else:
                config['yAxis'] = options['yAxis']

            if options.get('zAxis') == None: 
                config['zAxis'] = [samples[2]]
            else:
                config['zAxis'] = options['zAxis']
                
            if default_options.get('y_label') == None :
                config['yAxisTitle'] = 'y_axis'
            else:
                config['yAxisTitle'] = default_options['y_label']

            if default_options.get('z_label') == None :
                config['zAxisTitle'] = 'z_axis'
            else:
                config['zAxisTitle'] = default_options['z_label']
            
            if options.get('regressionLine') == True:
                options['extracode'] = f"C{object_id}.addRegressionLine();"

            if options.get('pointSize') != None:
                config['sizeBy'] = options['pointSize']
                sampleIndex = samples.index(options['pointSize'])
                #sampleIndex = variables.index(options['pointSize']) if options['transpose'] else samples.index(options['pointSize'])
                #samples.pop(sampleIndex)
                z[options['pointSize']] = [row[sampleIndex] for row in values]

            if options.get('colorScaleBy') != None:
                config['colorBy'] = options['colorScaleBy']
                sampleIndex = samples.index(options['colorScaleBy'])
                #sampleIndex = variables.index(options['colorScaleBy']) if options['transpose'] else samples.index(options['colorScaleBy'])
                #samples.pop(sampleIndex)
                z[options['colorScaleBy']] = [row[sampleIndex] for row in values]

            if options.get('shapeBy') != None:
                config['shapeBy'] = options['shapeBy']

        default_options['config_chart'] = config_chart
        html_string = self.canvasXpress_main(default_options)
        return html_string

    def scatterbubble2D(self, **user_options):
        default_options = { 'row_names': True, 'transpose': False}
        default_options.update(user_options)
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'ScatterBubble2D'
            if options.get('xAxis') == None: 
                config['xAxis'] = [samples[0]]
            else:
                config['xAxis'] = options['xAxis']
            if options.get('yAxis') == None:
                config['yAxis'] = [samples[1]]
            else:
                config['yAxis'] = options['yAxis']
            if options.get('zAxis') == None:
                config['zAxis'] = [samples[2]]
            else:
                config['zAxis'] = options['zAxis']
            if options.get('y_label') == None:
                config['yAxisTitle'] = 'y_axis'
            else:
                config['yAxisTitle'] = options['y_label']
            if options.get('z_label') == None:
                config['zAxisTitle'] = 'z_axis'
            else:
                config['zAxisTitle'] = options['z_label']
            if options.get('upper_limit') != None and options.get('lower_limit') != None and options.get('ranges') != None:
                diff = (options['upper_limit'] - options['lower_limit'])/options['ranges']
                sizes = [ options['lower_limit'] + n * diff for n in range(options['ranges'])]
                config['sizes'] = sizes
        default_options['config_chart'] = config_chart
        html_string = self.canvasXpress_main(default_options)
        return html_string
    
    def hexplot(self, **user_options):        
        default_options = { 'row_names': False, 'transpose': False, "bins": 30}
        default_options.update(user_options)
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Scatter2D'
            config.update({"binplotShape": "hexagon", "binplotBins":f"{options['bins']}",
                          "scatterType":"bin2d", "showScatterDensity":True})
            config['xAxis'] = [samples[0]] if options.get('xAxis') == None else options['xAxis']
            config['yAxis'] = [samples[1]] if options.get('yAxis') == None else options['yAxis']
            config["yAxisTitle"] = "y_axis" if options.get('y_label') == None else options['y_label']
            config["xAxisTitle"] = "x_axis" if options.get('x_label') == None else options['x_label']
            
        default_options['config_chart'] = config_chart
        html_string = self.canvasXpress_main(default_options)
        return html_string

    def radar(self, **user_options):
        default_options = {"subtype": ["line"]}
        default_options.update(user_options)
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config.update({'graphType': 'Circular', "circularType": "radar", 
                           "ringGraphType": options["subtype"], "smpOverlays": []})
            if len(options["show_factors"]) > 0:
                for factor in options['show_factors']:
                    if factor in x.keys() or factor == "-": config["smpOverlays"].append(factor)
        default_options['config_chart'] = config_chart
        html_string = self.canvasXpress_main(default_options)
        return html_string
    
    def ridgeline(self, **user_options):
        default_options = {"transpose": False, "bins": 30, "ridgelineScale":2}
        default_options.update(user_options)
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Scatter2D'
            config.update({"colorBy":"Factor", "ridgeBy":"Factor", "graphType":"Scatter2D",
                "hideHistogram":True, "histogramBins": f"{options['bins']}",
                "ridgelineScale": options['ridgelineScale'],
                "showFilledHistogramDensity":True, "showHistogramDensity":True
            })

            if options.get('group') == None:
                y_data = data_structure['y']
                y_data['smps'] = ["Sample"]
                transposed_values_to_flaten = list(map(lambda *x: list(x), *values))
                y_data['data'] = [[item] for sublist in transposed_values_to_flaten for item in sublist]
                y_data['vars'] = [f"s{id}" for id in range(len(data_structure['y']['data']))]
                reshaped_factor = [[sample]*len(values) for sample in samples]
                z['Factor'] = [item for sublist in reshaped_factor for item in sublist]
                #print("reshaped_factor:", len(reshaped_factor))
                #print("data:", len(data_structure['y']['data']))
                #print("vars:", len(data_structure['y']['vars']))
            else:
                config["ridgeBy"] = options['group']
                config["colorBy"] = options['group']
        
        default_options['config_chart'] = config_chart
        html_string = self.canvasXpress_main(default_options)
        return html_string
    
    def density(self, **user_options):
        default_options = {"transpose": False, "fillDensity": False, "median": False}
        default_options.update(user_options)
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Scatter2D'
            config.update({
                    "graphType":"Scatter2D",
                    "hideHistogram":True,
                    "showHistogram": options.get('group') or True,
                    "showFilledHistogramDensity":options['fillDensity'],
                    "showHistogramDensity":True,
                    "showHistogramMedian":options['median'],
            })
        
        default_options['config_chart'] = config_chart
        html_string = self.canvasXpress_main(default_options)
        return html_string        


    def dotplot(self, **user_options):
        default_options = { 'row_names': True, 'connect': False}
        default_options.update(user_options)
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Dotplot'
            if default_options.get('connect'):
                config['dotplotType'] = "stacked"
                config['connectBy'] = "Connect"
                z['Connect'] = [1] * len(variables)
        default_options['config_chart'] = config_chart
        html_string = self.canvasXpress_main(default_options)
        return html_string

    def heatmap(self, **user_options):
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            if default_options['format'] == "long":
                self.reshape_to_wide(samples, variables, x, z, values, 
                    var_idx=default_options["var_idx"], 
                    attr_smp_idxs=default_options["attr_smp_idxs"], 
                    attr_var_idxs=default_options["attr_var_idxs"])
                # TODO: ask yisas for smp_attr if name or number?
            config['graphType'] = 'Heatmap'
            extra_data = options.get('extra_data')
            if extra_data != None:
                extra_opts = {
                    'id': None,
                    'func': None,
                    'func_args': [],
                    'func_kwargs': {},
                    'fields': [],
                    'smp_attr': [],
                    'var_attr': [],
                    'segregate': [],
                    'show_factors': [],
                    'header': False,
                    'row_names': False,
                    'add_header_row_names': True,
                    'transpose': True
                }
                extra_opts.update(extra_data)
                values2, _, _, _, _ = self.get_data_for_plot(extra_opts)
                data_structure['y']['data2'] = values2
                config["guidesShow"] = True
                config["heatmapIndicatorPosition"] = "top"
                config["sizeBy"] = "Size"
                config["sizeByData"] = "data2"
        default_options = {'format': 'wide', "var_idx":"Factor", 
                        "attr_smp_idxs": [], "attr_var_idxs": [],
                        'row_names' : True, 'config_chart' : config_chart}
        default_options.update(user_options)
        html_string = self.canvasXpress_main(default_options)
        return html_string

    #Wide vs Long format https://en.wikipedia.org/wiki/Wide_and_narrow_data
    def boxplot(self, **user_options):
        default_options = { 'row_names' : True, 'header' : True, 'format': 'long' }
        default_options.update(user_options)
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Boxplot'
            series, group, segregate = None, None, None        
            
            if default_options['format'] == "wide": #USE THIS BLOCK WHEN THE INPUT TABLE IS IN WIDE FORMAT
                self.reshape_to_long(samples, variables, x, z, values, var_idx="Factor", smp_idx="Sample",
                        attr_smp_idxs=list(x.keys()), attr_var_idxs=[])
                #self.reshape(samples, variables, x, values)
                series = 'Factor'
                if not default_options.get('group'):
                    group = "Sample"
                elif len(default_options.get('group')) == 2:
                    group, segregate = default_options.get('group')
                elif len(default_options.get('group')) == 1:
                    group = default_options['group']
            
            elif default_options['format'] == "long": #USE IT WHEN THE INPUT TABLE IS IN LONG FORMAT
                if not default_options.get('group'):
                    #self.reshape(samples, variables, x, values)
                    self.reshape_to_long(samples, variables, x, z, values, var_idx="Factor", smp_idx="Sample",
                        attr_smp_idxs=list(x.keys()), attr_var_idxs=[])
                    series = 'Factor'
                elif len(default_options.get('group')) == 3:
                    series, group, segregate = default_options.get('group')
                elif len(default_options.get('group')) == 2:
                    series, group = default_options.get('group')
                elif len(default_options.get('group')) == 1:
                    series = default_options['group']
                    group = None

            # COLOR LOGIC WHEN NOT SPECIFIED (otherwise, user config takes precedence)
            if config.get("colorBy") == None: config["colorBy"] = series 
            # GROUPING LOGIC WHEN NOT SPECIFIED (otherwise, user config takes precedence)     
            if config.get("groupingFactors") == None: 
                if group == None: config["groupingFactors"] = [series]
                else: config["groupingFactors"] = [group, series]
            # SEGREGATION LOGIC WHEN NOT SPECIFIED (otherwise, user config takes precedence)
            if segregate != None and config.get("segregateSamplesBy") == None: 
                config["segregateSamplesBy"] = [segregate] 


            if options.get('add_violin') == True:
                config.update({ "showBoxplotIfViolin":True,
                                "showBoxplotOriginalData":True,
                                "showViolinBoxplot":True,
                                "jitter":True})
        default_options['config_chart'] = config_chart
        html_string = self.canvasXpress_main(default_options)
        return html_string

    def circular(self, **user_options):
        default_options = { 'ring_assignation': [], 'ringsType': [], 'ringsWeight': [] }
        default_options.update(user_options)
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Circular'
            config['segregateVariablesBy'] = ['Ring']
            if len(default_options['ringsType']) == 0:
                config['circularTrackGraphType'] = ['heatmap'] * len(variables)
            else:
                config['circularTrackGraphType'] = default_options['ringsType']
            if len(default_options['ringsWeight']) == 0:
                size = math.trunc(100/len(variables))
                config['circularTrackGraphWeight'] = [size] * len(variables)
            else:
                config['circularTrackGraphWeight'] = default_options['ringsWeight']
            if len(default_options['ring_assignation']) == 0:
                ring_assignation = [ i+1 for i in range(len(variables)) ]
            else:
                ring_assignation = [ i for i in default_options['ring_assignation'] ]
            z['Ring'] = ring_assignation
            config['circularTrackName'] = [ str(ring) for ring in ring_assignation ]
            links_id = default_options.get('links')
            if links_id != None:
                link_data = self.hash_vars.get(links_id)
                if link_data != None and len(link_data) > 0:
                    link_data, _, _ = self.get_data({'id' : links_id, 'fields' : [], 'add_header_row_names' : False, 'text' : True, 'transpose': False}) 
                    self.assign_rgb(link_data)
                    config['circularConnections'] = link_data
        default_options['config_chart'] = config_chart
        html_string = self.canvasXpress_main(default_options) 
        return html_string
    
    def circular_genome(self, **user_options): #TODO: test this method
        default_options = { 'ring_assignation': [], 'ringsType': [], 'ringsWeight': [] }
        default_options.update(user_options)
        
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config['graphType'] = 'Circular'
            config["arcSegmentsSeparation"] = 3
            config["colorScheme"] = "Tableau"
            config["colors"] = ["#332288","#6699CC","#88CCEE","#44AA99","#117733","#999933","#DDCC77","#661100","#CC6677","#AA4466","#882255","#AA4499"]
            config["showIdeogram"] = True

            coordinates = default_options["genomic_coordinates"]
            chrm = []
            pos = []
            tags2remove = []
            for i, var in enumerate(variables):
                coord = coordinates.get(var)
                if coord != None:
                    tag = re.sub(r"[^\dXY]", "", coord[0])
                    #tag = coord[0].gsub(/[^\dXY]/,'')
                    if tag == 'X' or tag == 'Y' or (int(tag) > 0 and int(tag) <= 22):
                        chrm.append(re.sub(r"[^\dXY]", "", coord[0]))
                        pos.append(coord[-1] - 1)
                    else:
                        tags2remove.append(i)
                else:
                    tags2remove.append(i)
            for i in tags2remove[::-1]:
                ent = variables.pop(i)
                warnings.warn(f"Feature {ent} has not valid coordinates") # Remove entities with invalid coordinates
            z['chr'] = chrm
            z['pos'] = pos
        default_options['config_chart'] = config_chart
        html_string = self.canvasXpress_main(default_options) 

        return html_string
    
    def scatter_polar(self, **user_options):
        default_options = {"subtype": ["line"]}
        default_options.update(user_options)
        def config_chart(options, config, data_structure, object_id):
            samples, variables, values, x, z = self.get_data_structure_vars(data_structure)
            config.update({'graphType': 'Circular', "circularType": "radar", "circularTrackGraphType": ["scatter"], "transpose": True,
                            "rAxisShow": True, "setMinR": 0, "setMaxR": 6.283185307179586,
                            'showLegend': True, "showSampleNames": False, "rAxisPercentShow": False,
                            "setMinY": 0, #"setMaxY": 5
                        })

            if options.get('radialAxis') == None: 
                config['yAxis'] = [variables[0]]
            else:
                config['yAxis'] = [options['radialAxis']]    

            if options.get('circularAxis') == None: 
                config['rAxis'] = variables[1]
            else:
                config['rAxis'] = options['circularAxis']

            #config['setMinY'] = min([val[variables.index(config['yAxis'][0])] for val in values])
            #config['setMaxY'] = max([val[variables.index(config['yAxis'][0])] for val in values])

            if options.get('pointSize') != None:
                config['sizeBy'] = options['pointSize']
                varIndex = variables.index(options['pointSize'])
                z[options['pointSize']] = [row[varIndex] for row in values]

            if options.get('colorScaleBy') != None:
                config['colorBy'] = options['colorScaleBy']
                varIndex = variables.index(options['colorScaleBy'])
                z[options['colorScaleBy']] = [row[varIndex] for row in values]

        default_options['config_chart'] = config_chart
        html_string = self.canvasXpress_main(default_options)
        return html_string


    #-------------------------------------------------------------------------------------
    # CANVASXPRESS METHODS
    #-------------------------------------------------------------------------------------
    def network(self, **user_options):
        import networkx as nx
        options = {
            'id': None,
            'func': None,
            'fields': [],
            'height': '600px',
            'width': '600px',
            'iterations': 50,
            'header': False,
            'row_names': False,
            'text' : True,
            'add_header_row_names' : True,
            'transpose': False,
            'method': 'elgrapho',
            'reference_nodes': [],
            'group_nodes': {},
        }
        options.update(user_options)
        net_data = self.hash_vars[options['id']]
        if type(net_data) is list:
            values, _, _, _, _ = self.get_data_for_plot(options)
            if values == None: return f"<div width=\"{options['width']}\" height=\"{options['height']}\" > <p>NO DATA<p></div>"
            graph = nx.Graph()
            graph.add_edges_from([tuple(pair) for pair in values])
            for n in graph.nodes: graph.nodes[n]['layer'] = 'single'
            layers = ['single']
            reference_nodes = options['reference_nodes']
            group_nodes = options['group_nodes']
        elif type(net_data) is dict:
            graph = net_data['graph']
            layers = net_data['layers']
            reference_nodes = net_data['reference_nodes']
            group_nodes = net_data['group_nodes']

        node_names = []
        features = {}
        features[options['method']] = True
        if options['method'] == 'cytoscape':
            temp_file = 'cytoscape.txt'
            model = self.cytoscape_network(options, graph, layers, reference_nodes, group_nodes)
        elif options['method'] == 'elgrapho':
            temp_file = 'elgrapho.txt'
            model = self.elgrapho_network(options, graph, layers, reference_nodes, group_nodes)
        elif options['method'] == 'sigma':
            temp_file = 'sigma.txt'
            model = self.sigma_network(options, graph, layers, reference_nodes, group_nodes)
        elif options['method'] == 'sigma2':
            temp_file = 'sigma2.txt'
            model = self.sigma2_network(options, graph, layers, reference_nodes, group_nodes)
        elif options['method'] == 'sigma4':
            temp_file = 'sigma4.txt'
            model = self.sigma4_network(options, graph, layers, reference_nodes, group_nodes)
        elif options['method'] == 'pyvis':
            temp_file = 'pyvis.txt'
            model, node_names = self.pyvis_network(options, graph, layers, reference_nodes, group_nodes)
        
        network = self.compress_data(model)
        string = self.renderize_child_template(self.get_internal_template(temp_file), 
            options=options, network=network, count_objects=self.count_objects, node_names=node_names)
        self.count_objects += 1

        if options.get('lazy_load') == True:
            local_report = self.get_local_report(string, features=features)
            width = re.sub('px', '', options['width'])
            heigth = re.sub('px', '', options['height'])
            string = self.embed_html(local_report, string = True, html_attribs= 'loading="lazy"', width=width, height=heigth )
        else:
            self.features.update(features)

        return string

    #TODO: test this method
    def get_nodes_colors(self, options, graph, layers, reference_nodes, group_nodes):
        import matplotlib
        import matplotlib.pyplot as plt
        colors = plt.get_cmap("tab10")
        groups_nodes_index = defaultdict(lambda: 0)
        add = 1 if len(reference_nodes) == 0 else 2 # If there are ref nodes, reserve group index 1 for them
        
        if options.get('group') == 'layer':
            for nodeID, attr in graph.nodes(data=True):
                groups_nodes_index[nodeID] = layers.index(attr['layer']) + add
        else:
            if len(group_nodes) > 0: 
                for i, gr in enumerate(group_nodes.values()):
                    for gr_node in gr: groups_nodes_index[gr_node] = i + add
        return groups_nodes_index, lambda color: matplotlib.colors.rgb2hex(colors(color))

    def clean_node_names(self, nodeID, regex):
        return re.sub(regex, '', nodeID)        

    #There is currently a deprecation warning when setting style for each node at the moment of defining them.
    #If at some point this functionallity breaks, here is how to fix it:
    #https://stackoverflow.com/questions/59583516/setting-a-style-bypass-at-element-creation-is-deprecated-when-specifying-sty
    def cytoscape_network(self, options, graph, layers, reference_nodes, group_nodes):
        model = {'nodes': [], 'edges': []}
        groups_index, get_colors = self.get_nodes_colors(options, graph, layers, reference_nodes, group_nodes)
        for nodeID in graph.nodes:
            color = 1 if nodeID in reference_nodes else groups_index[nodeID]
            model['nodes'].append({  'data': {'id': nodeID}, "style": {"background-color": get_colors(color)}  })
        #for n in graph.nodes: model['nodes'].append({'data': {'id' : n}}) #This is the former loop before adding colors
        for e in graph.edges: model['edges'].append({'data': {'source': e[0], 'target': e[1]}})
        return model 

    def elgrapho_network(self, options, graph, layers, reference_nodes, group_nodes):
        model = {'nodes': [], 'edges': []} 
        if options.get('layout') == 'forcedir':
            model['steps'] = 30 if options.get('steps') == None else options['steps']
        nodesIndex = {}
        groups_index, get_colors = self.get_nodes_colors(options, graph, layers, reference_nodes, group_nodes)
        for i, nodeID in enumerate(graph.nodes):
            nodesIndex[nodeID] = i
            group = 1 if nodeID in reference_nodes else groups_index[nodeID]
            model['nodes'].append({'group': group})
        for e in graph.edges: model['edges'].append({'from': nodesIndex[e[0]], 'to': nodesIndex[e[1]]})
        return model

    def sigma_network(self, options, graph, layers, reference_nodes, group_nodes):
        model = {'nodes': [], 'edges': []} 
        groups_index, get_colors = self.get_nodes_colors(options, graph, layers, reference_nodes, group_nodes)
        for nodeID in graph.nodes:
            color = 1 if nodeID in reference_nodes else groups_index[nodeID]
            model['nodes'].append({'id': nodeID, 'color': get_colors(color), 'x': random.randrange(1000),  'y': random.randrange(1000), 'size': 1})
        for i, e in enumerate(graph.edges): 
            model['edges'].append({'id': i, 'source': e[0], 'target': e[1], 'color': '#202020', 'size': 0.1})
        return model

    def sigma2_network(self, options, graph, layers, reference_nodes, group_nodes):
        model = {'nodes': [], 'edges': []} 
        groups_index, get_colors = self.get_nodes_colors(options, graph, layers, reference_nodes, group_nodes)
        for nodeID in graph.nodes:
            if nodeID in reference_nodes:
                color_ind = 1
                size = 8
                zindex= 3
            else:
                color_ind = groups_index[nodeID]
                if color_ind == 0: # is a non group node
                    if options.get('style') == 'safe': color_ind = '#FFFFFF'
                    size = 2
                    zindex= 1
                else: # is a group node
                    size = 4
                    zindex= 2
            if isinstance(color_ind, int):
                hex_color = get_colors(color_ind)
            else: # For some reason, the color is set in hex (string) so there is no need to find the color code
                hex_color = color_ind
            model['nodes'].append({'key': nodeID, 'attributes':{ 'label': nodeID, 'color': hex_color, 'size': size, 'zIndex': zindex}})
        if options.get('style') == 'safe':
            edge_attributes = {'size': 0.05, 'color': '#FFFFFF'}
        else:
            edge_attributes = {'size': 0.05}
        for i, e in enumerate(graph.edges): 
            model['edges'].append({'source': e[0], 'target': e[1], 'attributes': edge_attributes})
        return model

    def sigma4_network(self, options, graph, layers, reference_nodes, group_nodes):
        model = {'nodes': [], 'edges': []} 
        groups_index, get_colors = self.get_nodes_colors(options, graph, layers, reference_nodes, group_nodes)
        for nodeID in graph.nodes:
            if nodeID in reference_nodes:
                color_ind = 1
                size = 80
                zindex= 3
            else:
                color_ind = groups_index[nodeID]
                if color_ind == 0: # is a non group node
                    size = None
                    color_ind = None
                    zindex= None
                else: # is a group node
                    size = 40
                    zindex= 2
            if isinstance(color_ind, int):
                hex_color = get_colors(color_ind)
            else: # For some reason, the color is set in hex (string) so there is no need to find the color code
                hex_color = color_ind
            attr = { 'label': nodeID}
            if hex_color != None: attr['color'] = hex_color
            if size != None: attr['size'] = size
            if zindex != None: attr['zIndex'] = zindex
            model['nodes'].append({'key': nodeID, 'attributes': attr})
        for i, e in enumerate(graph.edges): 
            model['edges'].append({'source': e[0], 'target': e[1]})
        return model

    def pyvis_network(self, options, graph, layers, reference_nodes, group_nodes):
        model = {'nodes': [], 'edges': []}
        groups_index, get_colors = self.get_nodes_colors(options, graph, layers, reference_nodes, group_nodes)
        node_names = []
        shapes = ['dot',  'hexagon', 'square', 'triangle', 'triangleDown', 'diamond', 'star',  'circle', 'ellipse', 'box',]

        for nodeID, attr in graph.nodes(data=True):
            color_group = 1 if nodeID in reference_nodes else groups_index[nodeID]
            label = nodeID
            if options.get('clean_node_names') != None: label = self.clean_node_names(nodeID, options['clean_node_names'])
            node = {'id': nodeID, 'label': label, 'group': color_group, 'color': get_colors(color_group), 'size': 10}
            if options.get('shape') != None:
                if options.get('shape') == 'layer':
                    node['shape'] = shapes[layers.index(attr['layer'])]
                else:
                    if len(group_nodes) > 0: 
                        for i, gr in enumerate(group_nodes.values()):
                            for gr_node in gr: node['shape'] = i
            else:
                node['shape'] = 'dot'
            if options.get('size') != None: node['size'] = options['size']
            model['nodes'].append(node)
            node_names.append(nodeID)

        for i, e in enumerate(graph.edges(data=True)):
            weight = e[2].get('weight', 1)
            model['edges'].append({'from': e[0], 'to': e[1], 'width': weight})
        return model, node_names

    ##################################################################################
    # DIAGRAM CHART REPRESENTATION
    ###################################################################################
    def mermaid_chart(self, chart_sintaxis):
        self.features['mermaid'] = True #Mermaid graph objects
        mermaid_string = f"<pre class=\"mermaid\">\n{chart_sintaxis}\n</pre>"
        return mermaid_string
        
    #################################################################################
    # EMBED FILES
    ###################################################################################
    def make_rezisable(self, html_string, style):
        rezisable = f"<div class=\"resizable_img_regex\" {style}>{html_string}</div>"
        return rezisable
    
    def find_height_size_and_units(self, html_string):
        height_reg = re.search(r"height=['\"]?([0-9]+)([a-z%]{0,2})['\"]?", html_string)
        width_reg = re.search(r"width=['\"]?([0-9]+)([a-z%]{0,2})['\"]?", html_string)
        height, width, height_unit, width_unit = "", "", "", ""
        if height_reg:
            height, height_unit = height_reg.groups()
            if height_unit == '': height_unit = "px"          
        if width_reg:
            width, width_unit = width_reg.groups()
            if width_unit == '': width_unit = "px"

        if height: height = f"height: {height}{height_unit}; "        
        if width: width = f"width: {width}{width_unit}; "
        return height, width         

    def embed_img(self, img_file, img_attribs = '', bytesIO = False, rezisable = False, size_in="css", height=0, width=0):
        format = "png"
        style = ''
        if not img_attribs and (height > 0 or width > 0):
            height = width if height == 0 else height
            width = height if width == 0 else width
            img_attribs = f' width=\"{width}\" height=\"{height}\" '
        if size_in == "css":
            height, width = self.find_height_size_and_units(img_attribs)
            style = f'style=\"{height}{width}\"' if (height or width) else ''
        
        if bytesIO: img_base64 = base64.b64encode(img_file.getvalue()).decode('UTF-8')
        else:
            with open(img_file, 'rb') as f:
                img_base64 = base64.b64encode(f.read()).decode('UTF-8')
            format = os.path.basename(img_file).split('.')[-1]
                
        if rezisable:
            img_attribs = img_attribs + ' class="fitting_img"' # fitting_img add fitting_img class to img to apply css needed to expand img on drag
            img_string = f"<img {img_attribs} src=\"data:image/{format};base64,{img_base64}\">" 
            img_string = self.make_rezisable(img_string, style)
        else:
            img_string = f"<img {img_attribs+style} src=\"data:image/{format};base64,{img_base64}\">"
        return img_string

    def embed_pdf(self, pdf_file, pdf_attribs = None):
        with open(pdf_file, 'rb') as f:
                pdf_base64 = base64.b64encode(f.read()).decode('UTF-8')
        pdf_string = f"<embed {pdf_attribs} src=\"data:application/pdf;base64,{pdf_base64}\" type=\"application/pdf\"></embed>"
        return pdf_string

    def embed_html(self, html_file, width=600, height=600, border=True, html_attribs = "", string = False):
        if width == None: width = 600 # Some methods could pass to this method this parameter as None, check to avoid this
        if height == None: height = 600
        if not border and "style" in html_attribs: 
            html_attribs = html_attribs.replace("style=\"", "style=\"border:none;")
        elif not border: 
            html_attribs += " style=\"border:none;\""
        if string:
            html_string = html_file
        else:
            html_string = open(html_file, 'r').read()
        html_content = html_string.replace("\"", "'") # Replace double quotes with single quotes to avoid problems with HTML attributes
        iframed_html = f"<iframe width={width} height={height} {html_attribs} srcdoc=\"{html_content}\"></iframe>"
        return iframed_html

    #################################################################################
    # FIGURE AND TABLE NUMBERING
    ###################################################################################
    def add_figure(self, name):
        n_figure = f"{len(self.figures) + 1}"
        self.figures[name] = n_figure
        return n_figure

    def get_figure(self, name):
        n_figure = self.figures.get(name)
        if n_figure == None: n_figure = "NOT FOUND"
        return n_figure

    def add_table(self, name):
        n_table = f"{len(self.tables) + 1}"
        self.tables[name] = n_table
        return n_table

    def get_table(self, name):
        n_table = self.tables.get(name)
        if n_table == None: n_table = "NOT FOUND"
        return n_table

    #################################################################################
    # CLICKABLE ELEMENTS
    ###################################################################################
    def create_title(self, text, id=None, hlevel=1, indexable=True, clickable=False, t_id=None, clickable_text = '(Click me)', style="", css_class="py_accordion"):
        if style: style = f"style=\"{style}\""
        if indexable: self.headers.append([id, text, hlevel])
        if clickable:
            header = f"<h{hlevel} id=\"{id}\" {style} class=\"{css_class}\" onclick=\"hide_show_element('{t_id}')\">{text} {clickable_text}</h{hlevel}>"
        else:
            header = f"<h{hlevel} id=\"{id}\">{text}</h{hlevel}>"
        return header

    def create_collapsable_container(self, id, html_code, display='hidden'): #display ='visible'        
        visibility = "" if display == "hidden" else "open=''"
        return f"<details class='rep_html_det' {visibility} id=\"{id}\">\n<summary style=\"display: none;\"></summary>{html_code}\n</details>"

    def create_autocomplete_box(self, box_id, item_list, js_function_name, button_text = 'Search'):
        string = (
        f"<div>\n"
            f"<input id=\"{box_id}\" type=\"text\">\n"
            f"<button id=\"button_{box_id}\" onclick=\"{js_function_name}\" class=\"btn btn-secondary\" >{button_text}</button>\n"
        f"</div>\n"
        )
        self.dynamic_js.append(
            (f"document.addEventListener(\"DOMContentLoaded\", function(event){{\n" # Needed to wait to create DOM objects and add listeners to them
                f"autocomplete(document.getElementById(\"{box_id}\"), {self.decompress_code(self.compress_data(item_list))});\n"
            f"}});\n")
        )
        return string

    def create_header_index(self):
        if self.header_index:
            max_level = min([level for _, _, level in self.headers])
            
            if self.type_index == "contents_list":
                index = f"<h1>Table of contents</h1>\n"
                div_id = ""
            elif self.type_index == "menu":
                index = "<div id = 'top_skip'></div>"
                div_id = "id=\"floating-menu\""
                self.headers = [["top_skip", "Main", max_level]] + [[t_id, text, level] for t_id, text, level in self.headers if level == max_level]

            index += f"<div {div_id} >\n"            
            contents, levels = [], []
            for t_id, text, level in self.headers:
                contents.append(f"<a href=#{t_id}>{text}</a>")
                levels.append(level)
            index += self.make_html_list(contents, list_levels=levels)
            index += f"</div>\n"
        else:
            index=''
        return index

    def set_header(self):
        self.header_index = True

    ##################################################################################
    # METHODS FOR BETTER ARRANGEMENT OF ELEMENTS
    ###################################################################################

    def prettify_div(self, content, user_def_params={}, user_def_style_params={"overflow":"hidden", "display": "flex", "flex-direction": "row", "justify-content": "center"}):
        user_def_params = " ".join( [ key + "=\""+ value + "\"" for key,value in user_def_params.items()] ) if user_def_params else ""
        user_def_style_params = "style=\"" + "; ".join([":".join(pair) for pair in user_def_style_params.items()]) + "\"" if user_def_style_params else ""
        return f"<div {user_def_params} {user_def_style_params}>{content}</div>"
        
    ##################################################################################
    # UTILS
    ###################################################################################

    # Methods to capture other method ouput and inject in hash_vars
    # ----------------------------------------------------------------------------------
    def script2test(self, args, module=None, func_name = None):
        original_stdout = sys.stdout
        tmpfile = StringIO()
        sys.stdout = tmpfile
        func = getattr(module, func_name)      
        print(f"=> Exec {module} {func_name} {args}", file=sys.stderr)
        returned = func(args)
        printed = sys.stdout.getvalue()
        sys.stdout = original_stdout
        return returned, printed

    def strng2table(self, strng, fs="\t", rs="\n"):
        table = [row.split(fs) for row in strng.split(rs)][0:-1]
        return table

    def execute_command(self, args, func_name, module=None, out='std', name=['results'], string2table=True):
        output, stdout = self.script2test(re.sub("'", '', args).split(" "), module=module, func_name=func_name)
        if out == 'std':
            res = [stdout]
        elif out == 'out':
            res = [output]
        elif isinstance(out, list):
            res = [ CmdTabs.load_input_data(outpath) for outpath in out ]
            string2table = False # The data is a table so we no need to format the data
        if string2table: res = [ self.strng2table(r) for r in res ]
        for i, r in enumerate(res): self.hash_vars[name[i]] = r
    #-------------------------------------------------------------------------------------

    def get_matplotlib_units(self, source_unit, height, width, dpi):
        measures_to_inches = {'pixels': 1/dpi, 'inches': 1, "cm": 0.3937}
        chosen_matplot_factor = measures_to_inches[source_unit]
        matplot_height = chosen_matplot_factor * height
        matplot_width = chosen_matplot_factor * width
        inches_to_pixels_factor = dpi
        return matplot_height, matplot_width, inches_to_pixels_factor

    def check_dimensions(self, data):
        all_row_items = []
        for row in data:
            all_row_items.append(len(row))
        most_common_value = max(all_row_items, key=all_row_items.count)
        different_sizes = list(filter(lambda value: value != most_common_value, all_row_items))
        if len(different_sizes) == 0: print("Every row has the same number of items")
        else: print(f"Not every row has the same number of items. The most common row length was {most_common_value} and conflicted rows had {different_sizes} items")

    def fill(self, data, filler_func):
        for row_idx in range(len(data)):
            for col_idx in range(len(data[row_idx])):
                data[row_idx][col_idx] = filler_func(data[row_idx][col_idx])

    @staticmethod
    def get_color_palette(num, cmap="gist_rainbow"):
        import pylab
        cm = pylab.get_cmap(cmap)
        colors = []
        for i in range(num):
            color = cm(1.*i/num)  # color will now be an RGBA tuple
            colors.append(color)
        return colors
    
    @staticmethod
    def make_html_list(list_content, list_levels=[], list_types=[], default_type="ul"):
        triplets_list = Py_report_html._prepare_standard_triplet_list(list_content, list_levels, list_types, default_type)
        html_list = ""

        max_level = min([level for _, level, _ in triplets_list])
        last_level = 0
        stacked_list_types = []
        for content, level, list_type in triplets_list:
            if level > last_level:
                diff = level - last_level
                for i in range(diff): 
                    html_list += f"<{list_type}>\n"
                    stacked_list_types.append(list_type)
            
            if level < last_level: 
                diff = last_level - level
                for i in range(diff): 
                    last_list_type = stacked_list_types.pop()
                    html_list += f"</{last_list_type}>\n"
            
            html_list += f"<li>{content}</li>\n"
            last_level = level
        
        diff = last_level - max_level + 1
        for i in range(diff): 
            last_list_type = stacked_list_types.pop()
            html_list += f"</{last_list_type}>\n"
        
        return html_list
    
    @staticmethod
    def _prepare_standard_triplet_list(list_content, list_levels=[], list_types=[], default_type="ul"):
        list_levels = list_levels if list_levels else [1] * len(list_content)
        list_types = list_types if list_types else [default_type] * len(list_content)
        final_list = list(zip(list_content, list_levels, list_types))
        return final_list

    #------------------------------------------------------------------------

    def replace_deprecated_args(self, options, replace_dict):
        for old_opt, new_opt in replace_dict.items():
            if options.get(old_opt) and not options.get(new_opt):
                options[new_opt] = options[old_opt]
                warnings.warn(f"'{old_opt}' is deprecated, use '{new_opt}' from now on", DeprecationWarning, stacklevel=2)