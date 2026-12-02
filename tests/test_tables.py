#! /usr/bin/env python

#########################################################
# Load necessary packages
#########################################################

#import json
import math, random, json, pytest, os, re, copy
from collections import defaultdict
from io import BytesIO
import networkx as nx
import matplotlib
import matplotlib.pyplot as plt

from py_report_html.py_report_html import Py_report_html

ROOT_PATH= os.path.dirname(__file__)
DATA_TEST_PATH = os.path.join(ROOT_PATH, 'data')
JS_AND_CSS_LIBRARIES_PATH =  Py_report_html.JS_FOLDER
TEMPLATES_PATH = Py_report_html.TEMPLATES

### Defining auxiliary methods for testing purposes ###
def get_plot_data(reportObject, ObjectMethod, **cust_options):
    ObjectMethod(**cust_options) #This add the plot data and config as a string to self.html.plots_data and self.html.plots_data
    results = re.findall(r"=.+?;", reportObject.dynamic_js[0])[:-1]
    data, conf, events, info, afterRender = [json.loads(result[1:-1]) for result in results]
    canvas_call = re.search(r"Cobj_0.+", reportObject.dynamic_js[0], re.DOTALL).group(0)
    return data, conf, events, info, afterRender, canvas_call

class MockData:
    def __init__(self):
        self.data = True


#########################################################
# Define TESTS
#########################################################
@pytest.fixture()
def mockdata(): # as this was migrated from unittest we create a container class for testing data (MockData). See to split this file in several test files to simplify and work with only html report related methods
    mData = MockData()
    ### TABLE AND PLOT RELATED DATA FOR TESTING ###
    ## Creating py_report_html object and adding data to it ##
    mData.simple_table_id = "simple_table"
    mData.complex_table_id = "complex_table"
    mData.links_id = "links"
    mData.links = [
    ["red",     "gen1", "gen2"],
    ["red",     "gen3", "gen4"],
    ["black",   "gen1", "gen3"],
    ["black",   "gen2", "gen4"]]
    mData.empty_table_id = []
    mData.simple_table = list(map(lambda x: re.split(r"\s+", x),[
        "1	3",
        "2	4",
        "1	2",
        "4	9",
        "5	12",
        "5	10",
        "4	8",
    ]))
    mData.complex_table = list(map(lambda x: re.split(r"\s+", x),[
        "tissue  type    type2   liver   brain    cerebellum",
        "nerv    -       -       no      yes      yes",
        "pcr     -       -       true    true     false",
        "gen1    miRNA   tRNA    20      13       15",
        "gen2    miRNA   tRNA    40      60       30",
        "gen3    mRNA    ncRNA   100     85       12",
        "gen4    mRNA    ncRNA   85      10       41"
    ]))
    mData.table_no_rownames = list(map(lambda x: re.split(r"\s+", x),[
        "liver   brain  type     cerebellum",
        "20      13     miRNA    15",
        "40      60     miRNA    30",
        "100     85     mRNA     12",
        "85      10     mRNA     41"
    ]))
    mData.table_pair_long = list(map(lambda x: re.split(r"\s+", x),[
            "Phenotype  disease var_attr    smp_attr    val", 
            "Phenotype4    disease1    A  a    0.16",
            "Phenotype4    disease3    B  a  0.77",
            "Phenotype4    disease4    C  a  0",
            "Phenotype4    disease5    D  a  0.990",
            "Phenotype1    disease3    B  b  0.7",
            "Phenotype2    disease4    C  c  0.4",
            "Phenotype3    disease5    D  d  0.5"
    ]))
    mData.container = {"simple_table": mData.simple_table, "complex_table": mData.complex_table,
                        "table_no_rownames": mData.table_no_rownames, "links": mData.links,
                        "empty_table_id": mData.empty_table_id, "table_pair_long": mData.table_pair_long}
    mData.html_title = "Sample"

    ## Defining expected results ##
    mData.expected_var_attrs = [    #These are variable attributes, not the variables themselves        
        ["nerv", "no", "yes", "yes"],
        ["pcr", "true", "true", "false"]]
    mData.expected_smp_attrs = [    #These are sample attributes, not the samples themselves
        ["type" , "miRNA", "miRNA", "mRNA", "mRNA"],
        ["type2", "tRNA" , "tRNA" , "ncRNA", "ncRNA"]]
    mData.x_attrs = {"nerv":  ["no", "yes", "yes"], "pcr": ["true", "true", "false"]}
    mData.z_attrs = {"type": ["miRNA", "miRNA", "mRNA", "mRNA"], "type2": ["tRNA" , "tRNA" , "ncRNA", "ncRNA"]}
    
    mData.expected_data = [
        ["tissue", "liver", "brain", "cerebellum"],
        ["gen1",    20,      13,        15],
        ["gen2",    40,      60,        30],
        ["gen3",    100,     85,        12],
        ["gen4",    85,      10,        41]]
    mData.expected_variables = ["liver", "brain", "cerebellum"] #These are the actual samples
    mData.expected_samples = ["gen1", "gen2", "gen3", "gen4"] #These are the actual variables
    mData.expected_values = [
        [20,      13,     15],
        [40,      60,     30],
        [100,     85,     12],
        [85,      10,     41]]
    mData.expected_data_json = {
        "y": {
            "vars": mData.expected_samples, #For CanvasXpress, columns are samples instead of variables, so we flip these two
            "smps": mData.expected_variables,
            "data": mData.expected_values},
        "x": mData.x_attrs,
        "z": mData.z_attrs,
    }
    mData.expected_data_json_transposed = {
        "y": {
            "vars": mData.expected_variables,
            "smps": mData.expected_samples,
            "data": list(map(list, zip(*mData.expected_values)))},
        "x": mData.z_attrs,
        "z": mData.x_attrs,
    }
    mData.expected_heatmap = {
    'y': 
        {'vars': ['disease1', 'disease3', 'disease4', 'disease5'], 
        'smps': ['Phenotype4', 'Phenotype1', 'Phenotype2', 'Phenotype3'], 
        'data': [[0.16, 0.77, 0.0, 0.99], [0.0, 0.7, 0.0, 0.0], [0.0, 0.0, 0.4, 0.0], [0.0, 0.0, 0.0, 0.5]]}, 
    'x': {'smp_attr': ['a', 'b', 'c', 'd']}, 
    'z': {'var_attr': ['A', 'B', 'C', 'D']}
    }

    mData.options = {"id": mData.complex_table_id,
        "fields": [], #Default fields value if user does not specify
        "var_attr": [1,2], #Variable attributes
        "smp_attr": [1,2], #Sample attributes
        "styled": "bs", #Testing table boostrap style
        "cell_align": ["left"]*len(mData.complex_table[0]), #Testing table cells style options
        "attrib": {"span": 2, "bgcolor": "red"}, #Table atributes
        "add_header_row_names": False, 
        "header": True, 
        "row_names": True, 
        #"transpose": False, We are not testing this option as most of the functions (table, and the different plot functions) already set the expected behaviour according to the needs 
        "layout": "forcedir", #Testing graph layout
        "x_label": "x_axis", #Testing plots layout
        'title': 'Title',
        'alpha': 1,
        'theme': 'cx2'
        }
    mData.config = {
        'toolbarType' : 'under',
        'xAxisTitle' : mData.options['x_label'],
        'title' : mData.options['title'],
        "objectColorTransparency": mData.options["alpha"],
        "theme": mData.options["theme"]
    }
    
    ### GRAPH/NETWORK RELATED DATA FOR TESTING ###
    mData.graph = nx.Graph()
    mData.graph.add_edges_from([("A", "B"), ("B", "C"), ("C", "D"), ("D", "B"),
                                ("A", "X"), ("X", "Y"), ("Y", "Z"), ("Z", "X"),
                                ("A", "W")])
    for node in mData.graph.nodes(): mData.graph.nodes[node]["layer"] = "Phenotypes" if node in ["W","B","Y"] else "Patients"

    mData.reference_nodes = ["A"] #Reference nodes will have color index 1
    mData.group_nodes = {"com1": ["B", "C", "D"], "com2": ["X", "Y", "Z"]} #Nodes in group_nodes will have color index 2,3,4,etc like shown in the comment below
    mData.layers = ["Phenotypes", "Patients"] # The following colors index will be given: Phenotypes == 2, Patients == 3 

    mData.graph_list = []
    mData.graph_dict = {
        "graph": mData.graph, 
        "reference_nodes": mData.reference_nodes, 
        "group_nodes": mData.group_nodes, 
        "layers": mData.layers}

    for line in nx.generate_edgelist(mData.graph):
        mData.graph_list.append(line.split())

    mData.container.update({"graph_list": mData.graph_list, "graph_dict": mData.graph_dict})

    ### CREATING PY_REPORT_HTML OBJECT ###
    mData.html = Py_report_html(mData.container, title=mData.html_title, data_from_files = True, compress= False)

    ### REGEX PATTERNS FOR TESTING ###
    mData.pattern_html = re.compile(r"<html>.*</html>", re.DOTALL | re.IGNORECASE)
    mData.pattern_head = re.compile(r"<title>"+mData.html_title+r"</title>.*<head>.*</head>", re.DOTALL)
    mData.pattern_body_and_table = re.compile(r"<body.*<table .*"+('table_' + str(mData.html.count_objects)) + r".*</table>.*</body>", re.DOTALL)
    mData.pattern_ths = re.compile(r"<th.*?>.*?</th>.*"*4, re.DOTALL)
    mData.pattern_trs = re.compile(r"<tr.*?>.*?</tr>.*"*5, re.DOTALL)
    mData.pattern_script_tag = re.compile(r'<script type="text/javascript".*?>.*?</script>', re.DOTALL)
    mData.loaded_pattern_script_tag = re.compile(r'<script src=\"data:application/javascript;base64,', re.DOTALL)
    mData.pattern_css_stylesheet_tag = re.compile(r'<link rel="stylesheet" type="text/css".*?>', re.DOTALL)
    mData.loaded_pattern_css_stylesheet_tag = re.compile(r'<style type="text/css">.*?</style>', re.DOTALL)    
	
    return(mData)
      
# -------------------------------------------------------------------------------------
# RENDER TEMPLATE METHODS
# -------------------------------------------------------------------------------------    

def test_make_head(mockdata):
    mockdata.html.table(**mockdata.options)
    mockdata.html.make_head()

    assert re.search(mockdata.pattern_head, mockdata.html.all_report), f"Generated html head does not match the pattern"

def test_build_body(mockdata):
    table = mockdata.html.table(**mockdata.options)
    mockdata.html.build_body(table)
    assert re.search(mockdata.pattern_body_and_table, mockdata.html.all_report)
    assert re.search(mockdata.pattern_ths, mockdata.html.all_report)
    assert re.search(mockdata.pattern_trs, mockdata.html.all_report)

def test_build(mockdata):
    table = mockdata.html.table(**mockdata.options)
    mockdata.html.build(table)
    
    assert re.search(mockdata.pattern_html, mockdata.html.all_report)
    assert re.search(mockdata.pattern_head, mockdata.html.all_report)
    assert re.search(mockdata.pattern_body_and_table, mockdata.html.all_report)
    assert re.search(mockdata.pattern_ths, mockdata.html.all_report)
    assert re.search(mockdata.pattern_trs, mockdata.html.all_report)

# This test greatly changed after javascript stack rework, so it needs to be revised
#    def test_check_loaded_libraries_inside_html(self):
#        self.html.networks = ["cytoscape", "elgrapho", "sigma"]
#        self.html.dt_tables = ["mock_dt"]
#        self.html.bs_tables = ["mock_bs"]
#        self.html.plots_data = ["mock_plot"]
#        self.html.compress = True #In order to activate and load pako.js library too
#        
#        table = self.html.table(**self.options)
#        self.html.build(table)
#
#        sigma_cdn_filepath = str(files(TEMPLATES_PATH).joinpath('sigma_cdn.txt'))
#        self.assertTrue(sigma_cdn_filepath != "")
#        self.assertTrue(sigma_cdn_filepath != None)
#        self.assertTrue(sigma_cdn_filepath.endswith("sigma_cdn.txt"))        
#
#        #Asserting that all libraries are found inside the html
#        self.assertEqual(9, len(re.findall(self.pattern_script_tag, self.html.all_report)))
#        self.assertEqual(4, len(re.findall(self.loaded_pattern_script_tag, self.html.all_report)))
#
#        self.assertEqual(4, len(re.findall(self.pattern_css_stylesheet_tag, self.html.all_report)))
#        self.assertEqual(1, len(re.findall(self.loaded_pattern_css_stylesheet_tag, self.html.all_report)))

def test_get_report(mockdata):
    table = mockdata.html.table(**mockdata.options)
    mockdata.html.build(table)
    report = mockdata.html.get_report()
    assert mockdata.html.all_report, report

def test_write(mockdata):
    table = mockdata.html.table(**mockdata.options)
    mockdata.html.build(table)
    mockdata.html.write(os.path.join(DATA_TEST_PATH, "test.html"))
    file = open(os.path.join(DATA_TEST_PATH, "test.html"), "r")
    reread_html = "".join(file.readlines())
    file.close()
    
    assert os.path.isfile(os.path.join(DATA_TEST_PATH, "test.html")) == True
    assert mockdata.html.all_report, reread_html
    
    os.remove(os.path.join(DATA_TEST_PATH, "test.html"))

def test_load_js_libraries(mockdata):
    files = ["canvasXpress.min.js", "cytoscape.min.js", "ElGrapho.min.js", "pako.min.js"]
    loaded_js = mockdata.html.load_js_libraries(files)
    assert len(files), len(loaded_js)

def test_load_css(mockdata):
    css_library = ["canvasXpress.css"]
    loaded_css = mockdata.html.load_css(css_library)
    assert len(loaded_css), 1

def test_compress_decompress_data(mockdata):
    data = 'This is a test string'
    expected_data = '"This is a test string"'

    #Testing compression
    mockdata.html.compress = True
    compressed_data = mockdata.html.compress_data(data)
    future_decompressed_data = mockdata.html.decompress_code(compressed_data)
    expected_future_decompressed_data = 'JSON.parse(pako.inflate(atob("eJxTCsnILFYAokSFktTiEoXikqLMvHQlAFwnB/E="), { to: \'string\' }))'
    assert expected_future_decompressed_data, future_decompressed_data

    #Testing compress false case
    mockdata.html.compress = False
    compressed_data = mockdata.html.compress_data(data)
    decompressed_data = mockdata.html.decompress_code(compressed_data)
    assert expected_data, decompressed_data
#-------------------------------------------------------------------------------------
# DATA MANIPULATION METHODS
#-------------------------------------------------------------------------------------  
    
def test_select_complementary_items(mockdata):
    nodes = ["nodeA", "nodeB", "nodeC", "nodeD", "nodeF", "nodeG"]
    nodes_copy = copy.deepcopy(nodes)
    expected = ["nodeB", "nodeD", "nodeF"]
    returned = mockdata.html.select_complementary_items(nodes, [0, 2, 5])
    assert expected, returned
    assert nodes_copy, nodes #Testing that the original list is not modified

def test_extract_rows(mockdata):
    expected = [["1", "3"], ["5", "10"]]
    returned = mockdata.html.extract_rows(mockdata.simple_table, [0, 5])
    assert expected, returned

def test_extract_fields(mockdata):
    expected = [["true", "true", "false"], #Columns 3, 4, 5, row 2, complex table
                ["100",      "85",   "12"]] #Columns 3, 4, 5, row 5, complex table
    expected2 = [["tissue"], ["nerv"], ["pcr"], ["gen1"], ["gen2"], ["gen3"], ["gen4"]] #Column 0, all rows, complex table
    
    #Examples of positive fields selection
    returned = mockdata.html.extract_fields(mockdata.complex_table, fields=[3,4,5], del_rows=[0,1,3,4,6])
    returned2 = mockdata.html.extract_fields(mockdata.complex_table, fields=[0])
    assert expected, returned
    assert expected2, returned2

    #Examples of negative fields selection
    returned = mockdata.html.extract_fields(mockdata.complex_table, fields=[], del_fields=[0,1,2], del_rows=[0,1,3,4,6])
    returned2 = mockdata.html.extract_fields(mockdata.complex_table, fields=[], del_fields=[1,2,3,4,5])
    assert expected, returned
    assert expected2, returned2

def test_process_attributes(mockdata):
    options = copy.deepcopy(mockdata.options)
    expected_hashvar = copy.deepcopy(mockdata.html.hash_vars["complex_table"])
    
    table_to_treat = mockdata.html.hash_vars["complex_table"]
    #The aggregated attribute apply a transpose operation on the lists so dims[a,b] of sample fields becomes dims[b,a]
    returned_smp_attrs = mockdata.html.process_attributes(mockdata.html.extract_fields(table_to_treat, options['smp_attr']), options['var_attr'], aggregated = True)
    returned_var_attrs = mockdata.html.process_attributes(mockdata.html.extract_rows(table_to_treat, options['var_attr']), options['smp_attr'], aggregated = False)
            
    assert mockdata.expected_smp_attrs, returned_smp_attrs
    assert mockdata.expected_var_attrs, returned_var_attrs

    #Asserting equality of samples length with sample attributes length (checking the first of the two factors)
    assert len(mockdata.expected_samples), len(returned_smp_attrs[0][1:])
    #Asserting equality of variables length with variable attributes length (checking the first of the two factors)
    assert len(mockdata.expected_variables), len(returned_var_attrs[0][1:])

    #Checking that original table has not been modified as more plot calls will be done to the same table
    assert expected_hashvar, mockdata.html.hash_vars["complex_table"]


def test_extract_data(mockdata):
    expected_hashvar = copy.deepcopy(mockdata.html.hash_vars["complex_table"])
    expected_data_str = [
        ["tissue", "liver", "brain", "cerebellum"],
        ["gen1",    "20",   "13",       "15"],
        ["gen2",    "40" ,  "60",       "30"],
        ["gen3",    "100",  "85",       "12"],
        ["gen4",    "85" ,  "10",       "41"]]

    returned_data_str, returned_smp_attr, returned_var_attr = mockdata.html.extract_data(mockdata.options)
    assert expected_data_str, returned_data_str
    assert mockdata.expected_var_attrs, returned_var_attr
    assert mockdata.expected_smp_attrs, returned_smp_attr
    assert expected_hashvar, mockdata.html.hash_vars["complex_table"] #Checking that original table has not been modified as more plot calls will be done to the same table

    #Testing the table with colnames and no rownames with only one variable attribute (and no sample attribute) as this edge case is giving error 
    custom_options = copy.deepcopy(mockdata.options)
    custom_options["row_names"] = False
    custom_options["header"] = True
    custom_options["add_header_row_names"] = True
    custom_options["transpose"] = False
    custom_options["id"] = "table_no_rownames"
    custom_options["var_attr"] = []
    custom_options["smp_attr"] = [2]
    
    returned_data_str, returned_smp_attr, returned_var_attr = mockdata.html.extract_data(custom_options)
    assert [row[1:] for row in expected_data_str] == returned_data_str
    assert [] == returned_var_attr
    assert [["type", "miRNA", "miRNA", "mRNA", "mRNA"]] == returned_smp_attr

def test_add_header_row_names(mockdata):
    table_alone = [["1","3"],
                    ["2","4"]]
    table_custom_rownames = [["r1","1","3"],
                                ["r2","2","4"]]
    table_custom_headers = [["h1", "h2"], 
                            ["1","3"], 
                            ["2","4"]]
    
    expected_default = [['smp0', 'var0', 'var1'],
                        ["smp1", "1",   "3"],
                        ["smp2", "2",   "4"]]
    expected_custom_rowname_table = [['var0', 'var1', 'var2'], 
                                    ["r1",      "1",    "3"], 
                                    ["r2",      "2",    "4"]]
    expected_custom_header_table = [["smp0", "h1", "h2"], 
                                    ["smp1", "1",   "3"], 
                                    ["smp2", "2",   "4"]]

    user_options = {"add_header_row_names": True, "header": False, "row_names": False, "id":"mock"}
    user_options_with_header_names = {"add_header_row_names": True, "header": True, "row_names": False, "id":"mock"}
    user_options_with_row_names = {"add_header_row_names": True, "header": False, "row_names": True, "id":"mock"}

    #Testing function default filling options for headers and rows
    mockdata.html.add_header_row_names(table_alone, options=user_options)
    assert expected_default, table_alone

    #Testing user custom filling options for rows
    mockdata.html.add_header_row_names(table_custom_rownames, options=user_options_with_row_names)
    assert expected_custom_rowname_table, table_custom_rownames

    #Testing user custom filling options for headers
    mockdata.html.add_header_row_names(table_custom_headers, options=user_options_with_header_names)
    assert expected_custom_header_table, table_custom_headers

def test_transform_names_to_idx(mockdata):
    #Testing that when the slots are numeric, the keep the same
    options_copy = copy.deepcopy(mockdata.options)
    
    for slotname in ['fields', 'smp_attr', 'var_attr']:
        if options_copy.get(slotname): mockdata.html.transform_names_to_idx(options_copy, slotname) 

    assert mockdata.options['fields'] == options_copy['fields']
    assert mockdata.options['smp_attr'] == options_copy['smp_attr']
    assert mockdata.options['var_attr'] == options_copy['var_attr']

    #Testing that when the slots are names, they are transformed to the correct indexes
    options_copy = copy.deepcopy(mockdata.options)
    options_copy['fields'] =  ["tissue", "liver", "brain", "cerebellum"]
    options_copy['smp_attr'] = ["type", "type2"]
    options_copy['var_attr'] = ["nerv", "pcr"]

    for slotname in ['fields', 'smp_attr', 'var_attr']:
        if options_copy.get(slotname): mockdata.html.transform_names_to_idx(options_copy, slotname)

    assert [0,3,4,5] == options_copy['fields']
    assert [1,2] == options_copy['smp_attr']
    assert [1,2] == options_copy['var_attr']

def test_get_data(mockdata): #TODO: The emtpy case is returning an error in extract_data, so why is there a len(data) > 0 condition
    expected_hashvar = copy.deepcopy(mockdata.html.hash_vars["complex_table"])
    custom_options = copy.deepcopy(mockdata.options)
    custom_options["transpose"] = False
    returned_data, returned_smp_attrs, returned_var_attrs = mockdata.html.get_data(custom_options)
    assert mockdata.expected_data, returned_data
    assert mockdata.expected_var_attrs, returned_var_attrs
    assert mockdata.expected_smp_attrs, returned_smp_attrs
    assert expected_hashvar, mockdata.html.hash_vars["complex_table"] #Checking that original table has not been modified as more plot calls will be done to the same table

    #emtpy case
    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update({"id": "empty_table_id", "fields": [], "var_attr": [], "smp_attr": [], "add_header_row_names": False})
    returned_data, returned_smp_attrs, returned_var_attrs = mockdata.html.get_data(custom_options)
    assert [] == returned_data
    assert [] == returned_var_attrs
    assert [] == returned_smp_attrs


def test_get_data_transpose(mockdata):
    expected_hashvar = copy.deepcopy(mockdata.html.hash_vars["complex_table"])
    custom_options = copy.deepcopy(mockdata.options)
    custom_options["transpose"] = True
        
    transposed_data = list(map(list, zip(*mockdata.expected_data)))
    returned_data, returned_smp_attrs, returned_var_attrs = mockdata.html.get_data(custom_options)
    
    assert transposed_data, returned_data
    assert mockdata.expected_smp_attrs, returned_var_attrs
    assert mockdata.expected_var_attrs, returned_smp_attrs
    assert expected_hashvar, mockdata.html.hash_vars["complex_table"] #Checking that original table has not been modified as more plot calls will be done to the same table

def test_get_data_with_names_instead_of_indexes(mockdata):
    expected_hashvar = copy.deepcopy(mockdata.html.hash_vars["complex_table"])
    custom_options = copy.deepcopy(mockdata.options)
    custom_options["transpose"] = False
    custom_options["fields"] = ["tissue", "liver", "brain", "cerebellum"]
    custom_options["smp_attr"] = ["type", "type2"]
    custom_options["var_attr"] = ["nerv", "pcr"]
    
    returned_data, returned_smp_attrs, returned_var_attrs = mockdata.html.get_data(custom_options)
    
    assert mockdata.expected_data, returned_data
    assert mockdata.expected_var_attrs, returned_var_attrs
    assert mockdata.expected_smp_attrs, returned_smp_attrs
    assert expected_hashvar, mockdata.html.hash_vars["complex_table"]

#---------------------------------------------------------------------------------------------
# TABLE METHODS
#-------------------------------------------------------------------------------------    

def test_prepare_table_attribs(mockdata):
    atributes = {"align": "center", "bgcolor": "red"}
    expected = "bgcolor= \"red\" align= \"center\" "

    returned = mockdata.html.prepare_table_attribs(atributes)
    assert expected, returned

def test_get_col_n_row_span(mockdata):
    #Testing table with no span
    table_no_span = [[3, 9, 3], 
                    [4, 5, 6]]
    expected_no_span = [[1, 1, 1], #It is the same result for row and col span
                        [1, 1, 1]]
    
    rowspan, colspan = mockdata.html.get_col_n_row_span(table_no_span)
    assert expected_no_span, rowspan
    assert expected_no_span, colspan

    #Testing table with row and col span
    table_with_row_and_col_span = [
        ["title", "colspan", "colspan"], #A tittle spannin the three columns
        ["sample", "colspan", "expresion"], #sample spanning 2 columns and expresion
        ["nerv",    "brain",        3], # nerv spanning 2 rows, brain and value
        ["rowspan", "cerebellum",   4], # space spanned, cerebellum and value
    ]

    expected_row_span = [
        [1, 1, 1],
        [1, 1, 1], 
        [2, 1, 1], 
        [1, 1, 1]]
    
    expected_col_span = [
        [3, 1, 1],
        [2, 1, 1], 
        [1, 1, 1], 
        [1, 1, 1]]

    rowspan, colspan = mockdata.html.get_col_n_row_span(table_with_row_and_col_span)
    assert expected_row_span, rowspan
    assert expected_col_span, colspan

def test_get_span(mockdata):
    colspan = [[3, 1, 1], #A column of width 3 (spanning the whole width of the table)
                [2, 1, 1], #A column of width 2 and a column of width 1
                [1, 1, 1]] #Three columns of width 1
                    
    
    rowspan = [[1, 1, 1], #All the columns have height 1
                [1, 1, 2], #The first two columns have height 1 and the last has height 2 
                [1, 1, 1]] #The first two columns have height 1 and the last has height 2
    
    no_span = mockdata.html.get_span(colspan, rowspan, 0, 1) #0,1 means row and column for each of the lists (rowspan and colspan)
    field_with_2_colspan = mockdata.html.get_span(colspan, rowspan, 1, 0)
    field_with_3_colspan = mockdata.html.get_span(colspan, rowspan, 0, 0)
    field_with_2_rowspan = mockdata.html.get_span(colspan, rowspan, 1, 2)

    assert "" == no_span
    assert "colspan=\"2\"", field_with_2_colspan
    assert "colspan=\"3\"", field_with_3_colspan
    assert "rowspan=\"2\"", field_with_2_rowspan


def test_get_cell_align(mockdata):
    #In the options dictionary that we are testing 
    # we assigned options['cell_align'] key to ["left"] * length of columns
    expected = "align=\"left\""
    returned = mockdata.html.get_cell_align(mockdata.options['cell_align'], 1) #Testing a random element
    assert expected, returned

def test_table(mockdata):
    #defining a custom function to be used in the options dictionary and check if it works
    #It has to be a function that modifies the array_data in place        
    def change_to_zero(table):
        for idx, row in enumerate(table): table[idx] = [0 if type(item) in [int, float] else item for item in row]
    
    options = copy.deepcopy(mockdata.options)
    options["styled"] = "dt"
    options["func"] = change_to_zero
    tabla_html = mockdata.html.table(**options)
    
    n_excepted_headers, n_excepted_rows = 4, 5
    n_expected_td_tags, n_excepted_zeros = 16, 12

    returned_headers = re.findall(r"<th.*?>.*?</th>", tabla_html)
    returned_rows = re.findall(r"<tr.*?>.*?</tr>", tabla_html, flags=re.DOTALL)
    returned_td_tags = re.findall(r"<td.*?>.*?</td>", tabla_html)

    #Checking if object attributes (count_objects, dt_tables) changed
    assert mockdata.html.features["dt_tables"] == True
    assert 1, mockdata.html.count_objects

    #Checking if the number of headers, rows and items in the table is correct
    assert n_excepted_headers, len(returned_headers)
    assert n_excepted_rows, len(returned_rows)
    assert n_expected_td_tags, len(returned_td_tags)

    #Checkinf if custom function is being applied if defined in user_options dictionary
    returned_zeros = re.findall(r"<td.*?>\s*0\s*</td>", tabla_html, flags=re.DOTALL)
    assert n_excepted_zeros, len(returned_zeros)


#-------------------------------------------------------------------------------------
# CANVASXPRESS METHODS
#-------------------------------------------------------------------------------------

def test_get_data_for_plot(mockdata):
    expected_hashvar = copy.deepcopy(mockdata.html.hash_vars["complex_table"])
    custom_options = copy.deepcopy(mockdata.options)
    custom_options["transpose"] = False
    values, smp_attr, var_attr, samples, variables = mockdata.html.get_data_for_plot(custom_options)

    assert mockdata.expected_values == values
    assert mockdata.expected_var_attrs == var_attr
    assert mockdata.expected_smp_attrs == smp_attr
    assert mockdata.expected_samples == variables #For CanvasXpress, columns are samples instead of variables, so we flip these two
    assert mockdata.expected_variables == samples
    assert expected_hashvar == mockdata.html.hash_vars["complex_table"] #Checking that original table has not been modified as more plot calls will be done to the same table

    #Transposing the table
    custom_options["transpose"] = True
    values, smp_attr, var_attr, samples, variables = mockdata.html.get_data_for_plot(custom_options)

    assert mockdata.expected_data_json_transposed["y"]["data"] == values
    assert mockdata.expected_smp_attrs == sorted(var_attr)
    assert mockdata.expected_var_attrs == sorted(smp_attr)
    assert mockdata.expected_variables == variables
    assert mockdata.expected_samples == samples

    #Giving the table default rownames
    custom_options["row_names"] = False
    custom_options["header"] = True
    custom_options["add_header_row_names"] = True
    custom_options["transpose"] = False
    custom_options["id"] = "table_no_rownames"
    custom_options["var_attr"] = []
    custom_options["smp_attr"] = [2]
    
    values, smp_attr, var_attr, samples, variables = mockdata.html.get_data_for_plot(custom_options)
    assert [] == var_attr
    assert [["type", "miRNA", "miRNA", "mRNA", "mRNA"]] == smp_attr
    assert mockdata.expected_data_json["y"]["data"] == values
    assert ["liver", "brain", "cerebellum"] == samples
    assert ['smp1', 'smp2', 'smp3', 'smp4'] == variables

def test_initialize_extracode(mockdata):
    #without options defined
    assert "\n", mockdata.html.initialize_extracode(mockdata.options)
    #with user-defined option
    user_options = copy.deepcopy(mockdata.options)
    user_options["extracode"] = "adding extra code"
    assert "adding extra code\n", mockdata.html.initialize_extracode(user_options)

def test_add_canvas_attr(mockdata):
    return_var_reshaped = {}
    return_smp_reshaped = {}
    mockdata.html.add_canvas_attr(return_smp_reshaped, mockdata.expected_smp_attrs) #Modifies return_var_reshaped in place
    mockdata.html.add_canvas_attr(return_var_reshaped, mockdata.expected_var_attrs) #Modifies return_smp_reshaped in place
    assert mockdata.x_attrs == return_var_reshaped
    assert mockdata.z_attrs == return_smp_reshaped

def test_segregate_data(mockdata):
    variables_to_segregate = {"var": ["nerv", "pcr"], "smp": ["type", "type2"]} 
    expected = {"segregateVariablesBy": ["nerv", "pcr"], "segregateSamplesBy": ["type", "type2"]}
    returned = mockdata.html.segregate_data(variables_to_segregate)
    assert expected, returned

def test_assign_rgb(mockdata):
    test_data = [["red", "A", "B"], ["yellow", "C", "D"], ["blue", "E", "F"]]
    expected = [["rgb(255,0,0)", "A", "B"], ["rgb(255,255,0)", "C", "D"], ["rgb(0,0,255)", "E", "F"]]
    mockdata.html.assign_rgb(test_data) #Modifies test_data in place
    assert expected == test_data

    #Testing if it raises an error when the color is not defined
    with pytest.raises(Exception): mockdata.html.assign_rgb([["pink", "A", "B"],["yellow", "C", "D"]])

def test_reshape(mockdata):
    returned_x = copy.deepcopy(mockdata.x_attrs)
    expected_x = {key: value*len(mockdata.expected_variables) for key, value in mockdata.x_attrs.items()}
    expected_x["Factor"] =  [item for pack in [[var] * len(mockdata.expected_samples) for var in mockdata.expected_variables] for item in pack]
    expected_samples = mockdata.expected_samples + [item for pack in #Unpacking results of nested list compreh...
                                                [[f"{sample}_{times}" for sample in mockdata.expected_samples] for times in range(0,len(mockdata.expected_variables)-1)] 
                                                for item in pack] #Unpacking
    expected_variables = ['vals']
    expected_values = [[20, 13, 15, 40 , 60, 30, 100, 85, 12, 85, 10, 41]]

    returned_samples, returned_variables, returned_values = copy.deepcopy(mockdata.expected_samples), copy.deepcopy(mockdata.expected_variables), copy.deepcopy(mockdata.expected_values)
    mockdata.html.reshape_to_long(returned_samples, returned_variables, returned_x, {}, returned_values, var_idx="Factor", 
                    attr_smp_idxs=list(returned_x.keys())) #Modifies samples, variables, x and values in place

    #print("-----------------------TESTING reshape_to_long-----------------------")
    #print("\n\n samples:\n", returned_samples, "\n\n variables:\n", returned_variables, "\n\n values: \n", returned_values, "\n\n")
    #for key, value in returned_x.items(): print(f"attr {key}: \n", value, "\n\n")

    assert expected_variables == returned_variables
    assert expected_x == returned_x
    assert expected_values == returned_values
    assert expected_samples == returned_samples

def test_inject_attributes(mockdata):
    x_factors = {"factor1": ["A", "B", "B", "A"], 
                "factor2": ["Y", "Y", "N", "N"]}
    
    z_factors = {"factor3": [True, True, True, False, False],
                "factor4": [True, False, True, False, True]}

    #Testing with no additional added factors (it should return the same json)
    expected_json = copy.deepcopy(mockdata.expected_data_json)
    returned_json = copy.deepcopy(mockdata.expected_data_json)
    mockdata.html.inject_attributes(returned_json, mockdata.options, "x")
    mockdata.html.inject_attributes(returned_json, mockdata.options, "z")

    assert expected_json == returned_json

    #Testing with additional added factors
    expected_json["x"].update(x_factors)
    expected_json["z"].update(z_factors)

    custom_options = copy.deepcopy(mockdata.options)
    custom_options["inject_smp_attr"] = x_factors
    custom_options["inject_var_attr"] = z_factors
    mockdata.html.inject_attributes(returned_json, custom_options, "x")
    mockdata.html.inject_attributes(returned_json, custom_options, "z")
    
    assert expected_json == returned_json

def test_tree_from_file(mockdata):
    returned = mockdata.html.tree_from_file(os.path.join(DATA_TEST_PATH, "tree.txt"))
    expected = "(HXK4:0.242204,(HXK3:0.235823,(HXK1:0.133043,HXK2:0.133043):0.102781):0.00638098);"
    assert returned, expected 

    returned2 = mockdata.html.tree_from_file(os.path.join(DATA_TEST_PATH, "tree2.txt"))
    expected2 = "(((2:0.000358295,3:0.000358295):0.00654867,(4:0.00350737,((5:0.000716589,6:0.000716589):0.0027152,(7:0.00436671,(8:0.00244088,(9:0.00201541,(10:0.00152275,(11:0.000537442,(12:0.000358295,13:0.000358295):0.000179147):0.00098531):0.000492655):0.000425475):0.00192583):-0.000934925):7.55778e-05):0.0033996):0.000200688,(((14:0.00161233,15:0.00161233):0.00223934,((16:0.00125403,17:0.00125403):0.00232891,((18:0.000716589,19:0.000716589):0.00152275,(20:0.00107488,21:0.00107488):0.00116446):0.0013436):0.000268721):0.00217916,((22:0.00214977,23:0.00214977):0.00181387,(24:0.00295593,(((1:0.000358295,25:0.000358295):0,26:0.000358295):0.00160113,(27:0.00143318,(28:0.000716589,((29:0.000358295,30:0.000358295):0.000179147,31:0.000537442):0.000179147):0.000716589):0.000526245):0.000996507):0.0010077):0.00206719):0.00107683);"
    assert returned2, expected2

def test_set_tree(mockdata):
    #Setting tree2 as var to the heatmap
    user_options = copy.deepcopy(mockdata.options)
    user_options.update({"tree": os.path.join(DATA_TEST_PATH, "tree2.txt"), "treeBy": "v"})
    returned_config = copy.deepcopy(mockdata.config)
    expected_tree2= "(((2:0.000358295,3:0.000358295):0.00654867,(4:0.00350737,((5:0.000716589,6:0.000716589):0.0027152,(7:0.00436671,(8:0.00244088,(9:0.00201541,(10:0.00152275,(11:0.000537442,(12:0.000358295,13:0.000358295):0.000179147):0.00098531):0.000492655):0.000425475):0.00192583):-0.000934925):7.55778e-05):0.0033996):0.000200688,(((14:0.00161233,15:0.00161233):0.00223934,((16:0.00125403,17:0.00125403):0.00232891,((18:0.000716589,19:0.000716589):0.00152275,(20:0.00107488,21:0.00107488):0.00116446):0.0013436):0.000268721):0.00217916,((22:0.00214977,23:0.00214977):0.00181387,(24:0.00295593,(((1:0.000358295,25:0.000358295):0,26:0.000358295):0.00160113,(27:0.00143318,(28:0.000716589,((29:0.000358295,30:0.000358295):0.000179147,31:0.000537442):0.000179147):0.000716589):0.000526245):0.000996507):0.0010077):0.00206719):0.00107683);"

    mockdata.html.set_tree(user_options, returned_config)
    assert returned_config["varDendrogramNewick"], expected_tree2
    assert returned_config["varDendrogramUseHeight"] == True
    assert returned_config["varDendrogramHang"] == False

    #Setting tree as smp to the heatmap
    user_options = copy.deepcopy(mockdata.options)
    user_options.update({"tree": os.path.join(DATA_TEST_PATH, "tree.txt"), "treeBy": "s"})
    returned_config = copy.deepcopy(mockdata.config)
    expected_tree= "(HXK4:0.242204,(HXK3:0.235823,(HXK1:0.133043,HXK2:0.133043):0.102781):0.00638098);"

    mockdata.html.set_tree(user_options, returned_config)
    assert returned_config["smpDendrogramNewick"], expected_tree
    assert returned_config["smpDendrogramUseHeight"] == True
    assert returned_config["smpDendrogramHang"] == False


### TESTS FOR CANVASXPRESS PLOTS ###

def test_barplot(mockdata):
    custom_options = copy.deepcopy(mockdata.options)
    custom_options["title"] = "My_barplot"
    custom_options["extracode"] = "adding extra code"
    
    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({"title": "My_barplot", "graphType": "Bar"})
    obj_id = "obj_0"
    
    data, conf, events, info, afterRender, obj_0 = get_plot_data(mockdata.html, mockdata.html.barplot, **custom_options)
    assert len(mockdata.html.dynamic_js), 1 #Checking if there is only one plot data and config save == cted_data_json_transposed, data == config, conf == (events)    #Checking if events is Fals
    assert info == False  #Checking if info is False
    assert len(afterRender), 0 #Checking if afterRender is empt == obj_id in obj_0 and "adding extra code" in obj_0) #Checking if the object id is in the string and if the extra code is ther
    
def test_line(mockdata):
    expected_config = copy.deepcopy(mockdata.config)
    expected_config["graphType"]= "Line"
    data, conf, events, info, afterRender, obj_0 = get_plot_data(mockdata.html, mockdata.html.line, **mockdata.options)
    assert [mockdata.expected_data_json_transposed, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_barline(mockdata):
    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update({"xAxisTitle": "Expression of genes 1 and 2 (bars)",
                            "xAxis2Title": "Expression of genes 3 and 4 (lines)",
                            "xAxis": ["lung"], "xAxis2": ["liver"] })
    
    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({ "graphType": "BarLine",
                            "lineType": "spline",
                            "xAxis": ["lung"],
                            "xAxis2": ["liver"],})
    
    data, conf, events, info, afterRender, canvas_function_call = get_plot_data(mockdata.html, mockdata.html.barline, **custom_options)
    assert [mockdata.expected_data_json_transposed, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_dotline(mockdata):
    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update({"xAxisTitle": "Expression of genes 1 and 2 (bars)",
                            "xAxis2Title": "Expression of genes 3 and 4 (lines)",
                            "xAxis": ["lung"], "xAxis2": ["liver"] })
    
    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({ "graphType": "DotLine",
                            "lineType": "spline",
                            "xAxis": ["lung"],
                            "xAxis2": ["liver"],})
    
    data, conf, events, info, afterRender, canvas_function_call = get_plot_data(mockdata.html, mockdata.html.dotline, **custom_options)
    assert [mockdata.expected_data_json_transposed, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_arealine(mockdata):
    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update({"xAxisTitle": "Expression of genes 1 and 2 (bars)",
                            "xAxis2Title": "Expression of genes 3 and 4 (lines)",
                            "xAxis": ["lung"], "xAxis2": ["liver"] })
    
    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({ "graphType": "AreaLine",
                            "lineType": "rect",
                            "xAxis": ["lung"],
                            "xAxis2": ["liver"],
                            "objectBorderColor":"false",
                        "objectColorTransparency":0.7})
    
    data, conf, events, info, afterRender, canvas_function_call = get_plot_data(mockdata.html, mockdata.html.arealine, **custom_options)
    assert [mockdata.expected_data_json_transposed, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_area(mockdata):
    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update({"xAxisTitle": "Expression of genes 1 and 2 (bars)",
                            "xAxis2Title": "Expression of genes 3 and 4 (lines)",
                            "xAxis": ["lung"], "xAxis2": ["liver"] })
    
    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({ "graphType": "Area",
                            "lineType": "rect",
                            "objectBorderColor":"false",
                            "objectColorTransparency":0.7,})
    
    data, conf, events, info, afterRender, canvas_function_call = get_plot_data(mockdata.html, mockdata.html.area, **custom_options)
    assert [mockdata.expected_data_json_transposed, expected_config, False, False, []] == [data, conf, events, info, afterRender]       

def test_stacked(mockdata):
    expected_config = copy.deepcopy(mockdata.config)
    expected_config["graphType"]= "Stacked"
    data, conf, events, info, afterRender, obj_0 = get_plot_data(mockdata.html, mockdata.html.stacked, **mockdata.options)
    assert [mockdata.expected_data_json_transposed, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_stackedline(mockdata):
    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update({"xAxisTitle": "Expression of genes 1 and 2 (bars)",
                            "xAxis2Title": "Expression of genes 3 and 4 (lines)",
                            "xAxis": ["lung"], "xAxis2": ["liver"] })
    
    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({ "graphType": "StackedLine",
                            "lineType": "spline",
                            "xAxis": ["lung"],
                            "xAxis2": ["liver"],})
    
    data, conf, events, info, afterRender, canvas_function_call = get_plot_data(mockdata.html, mockdata.html.stackedline, **custom_options)
    assert [mockdata.expected_data_json_transposed, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_corplot(mockdata):
    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({"graphType": "Correlation", "correlationAxis": "samples"})
    data, conf, events, info, afterRender, obj_0 = get_plot_data(mockdata.html, mockdata.html.corplot, **mockdata.options)
    assert [mockdata.expected_data_json, expected_config, False, False, []] ==     [data, conf, events, info, afterRender]
    
def test_pie(mockdata):
    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({"graphType": "Pie", "showPieGrid": True, "xAxis": mockdata.expected_variables})
    data, conf, events, info, afterRender, obj_0 = get_plot_data(mockdata.html, mockdata.html.pie, **mockdata.options)
    expected_config.update({"layout": f"{math.ceil(len(mockdata.expected_samples)/2)}X2",
                            "showPieSampleLabel": True})
    assert [mockdata.expected_data_json, expected_config, False, False, []] ==     [data, conf, events, info, afterRender]

def test_dotplot(mockdata):
    custom_options = copy.deepcopy(mockdata.options)
    custom_options["connect"] = True
    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({"graphType": "Dotplot", "dotplotType": "stacked", "connectBy": "Connect"})
    custom_data_json = mockdata.expected_data_json_transposed
    custom_data_json["z"]["Connect"] = [1] * len(mockdata.expected_data_json_transposed["y"]["vars"])

    data, conf, events, info, afterRender, obj_0 = get_plot_data(mockdata.html, mockdata.html.dotplot, **custom_options)
    assert [custom_data_json, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_heatmap(mockdata):
    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({"graphType": "Heatmap"})
    data, conf, events, info, afterRender, obj_0 = get_plot_data(mockdata.html, mockdata.html.heatmap, **mockdata.options)
    assert [mockdata.expected_data_json_transposed, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_heatmap_long(mockdata):
    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({"graphType": "Heatmap"})
    mockdata.options.update({'format':"long", "id": "table_pair_long",
        "var_idx":"disease", 
        "attr_smp_idxs": ["smp_attr"], 
        "attr_var_idxs": ["var_attr"], "var_attr": [], "smp_attr": [1,2,3], "header": True,
        'row_names' : True})
    data, conf, events, info, afterRender, obj_0 = get_plot_data(mockdata.html, mockdata.html.heatmap, **mockdata.options)
    assert [mockdata.expected_heatmap, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_boxplot_without_factor(mockdata):
    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({"graphType": "Boxplot",
                                "showBoxplotIfViolin":True,
                            "showBoxplotOriginalData":True,
                            "showViolinBoxplot":True,
                            "jitter":True})

    ##### First test With default options, no groups defined
    user_options = copy.deepcopy(mockdata.options)
    user_options["add_violin"] = True

    #Although no change is done in boxplot method, the data is being modified in 
    #canvasXpress_main method, at line 424, with 'if options.get('mod_data_structure') == 'boxplot':'
    custom_data_json = copy.deepcopy(mockdata.expected_data_json_transposed)
    custom_data_json["y"]["smps"] = None
    custom_data_json.update({ 'x' : {'Factor' : mockdata.expected_data_json_transposed["y"]["smps"]}})

    data, conf, events, info, afterRender, obj_0 = get_plot_data(mockdata.html, mockdata.html.boxplot, **user_options)
    assert [custom_data_json, expected_config, False, False, []] == [data, conf, events, info, afterRender]      
    ###### TODO: Pending to do the test with groups defined. Ask Pedro about the possible options for groups, groupingFactors and extracode 
    assert "groupSamples([\"Factor\"]);" in obj_0

def test_boxplot_with_one_factor(mockdata):
    user_options = copy.deepcopy(mockdata.options)
    user_options["group"] = "type"

    expected_samples = copy.deepcopy(mockdata.expected_data_json_transposed["y"]["smps"])
    expected_variables = copy.deepcopy(mockdata.expected_data_json_transposed["y"]["vars"])
    expected_values = copy.deepcopy(mockdata.expected_data_json_transposed["y"]["data"])
    expected_x = copy.deepcopy(mockdata.expected_data_json_transposed["x"])
    expected_z = copy.deepcopy(mockdata.expected_data_json_transposed["z"])

    #We have to reshape the data, variables and samples to be able to use the boxplot method if only one factor is defined
    mockdata.html.reshape_to_long(expected_samples, expected_variables, expected_x, expected_z, expected_values)

    expected_data_json = {          
        'y' : {
            'vars' : expected_variables,
            'smps' : expected_samples,
            'data' : expected_values
        },
        'x' : expected_x,
        'z' : expected_z
    } 

    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({"graphType": "Boxplot"})
    expected_config["groupingFactors"] = ["Factor", "type"]
    expected_config["colorBy"] = "Factor"
    expected_config["segregateSamplesBy"] = ["type"]


    data, conf, events, info, afterRender, obj_0 = get_plot_data(mockdata.html, mockdata.html.boxplot, **user_options)
    assert [expected_data_json, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_boxplot_with_two_factors(mockdata):
    user_options = copy.deepcopy(mockdata.options)
    user_options["group"] = ["type", "type2"]

    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({"graphType": "Boxplot"})
    expected_config["groupingFactors"] = ["type", "type2"]
    expected_config["colorBy"] = "type"
    expected_config["segregateSamplesBy"] = ["type2"]

    data, conf, events, info, afterRender, obj_0 = get_plot_data(mockdata.html, mockdata.html.boxplot, **user_options)
    assert [mockdata.expected_data_json_transposed, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_circular_default(mockdata):
    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update({'ringsType': [], 'ringsWeight': [], 'ring_assignation': [], "links": None})

    expected_config = copy.deepcopy(mockdata.config)
    n_variables = len(mockdata.expected_data_json_transposed["y"]["vars"])
    expected_config.update({"graphType": "Circular", "segregateVariablesBy": ["Ring"],
                            "ringGraphType": ['heatmap'] * n_variables,
                            "ringGraphWeight": [math.trunc(100/n_variables)] * n_variables})

    data, conf, events, info, afterRender, obj_0 = get_plot_data(mockdata.html, mockdata.html.circular, **custom_options)

    #We need to modify these variables after applying the function to get the expected default value we want to check
    custom_options.update({"ring_assignation": [ str(i+1) for i in range(n_variables) ]})
    custom_data_json = copy.deepcopy(mockdata.expected_data_json_transposed)
    custom_data_json["z"].update({'Ring' : custom_options['ring_assignation']})
    
    assert [custom_data_json, expected_config, False, False, []] == [data, conf, events, info, afterRender]
    
def test_circular_with_links_and_custom_options(mockdata):
    expected_links = copy.deepcopy(mockdata.links)
    mockdata.html.assign_rgb(expected_links)

    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update(
        {"ringsType": ['dot', "heatmap", 'bar'], #The plot in each ring
            "links": mockdata.links_id, #Links between variables
            'ringsWeight': [30, 60, 10], #Width of each ring (it needs to sum up 100)
            'ring_assignation': ["1", "2", "2", "3"], #Ring to which each variable belongs. In this example 1 means dotplot, 2 means heatmap and 3 means bar. So gene1 will be in dotplot, gene2 and gene3 in heatmap and gene4 in bar
            'segregate': {"smp": ["nerv"]} #Portions of the ring are cut according to the number of factors in that sample attribute
            }
    )

    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update(
        {"graphType": "Circular", 
        "segregateVariablesBy": ["Ring"],
        "ringGraphType": ['dot', "heatmap", 'bar'],
        "ringGraphWeight": [30, 60, 10],
        "connections": expected_links})
    
    data, conf, events, info, afterRender, obj_0 = get_plot_data(mockdata.html, mockdata.html.circular, **custom_options)

    custom_data_json = copy.deepcopy(mockdata.expected_data_json_transposed)
    print(custom_data_json)
    custom_data_json["z"].update({'Ring' : custom_options['ring_assignation']})
    
    assert [custom_data_json, expected_config, False, False, []] == [data, conf, events, info, afterRender]
    #Testing that the function segregateSamplesBy is used
    assert f"segregateSamples(['nerv'])" in obj_0


def test_scatter2D(mockdata):
    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update({"regressionLine": True, "y_label": "custom_y_axis", "add_densities": True,
                            "pointSize": mockdata.expected_variables[0],
                            "colorScaleBy": mockdata.expected_variables[1]})

    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({ "graphType": "Scatter2D", 
                            'xAxis': [mockdata.expected_variables[0]], 
                            'yAxis': mockdata.expected_variables[1:], "yAxisTitle": "custom_y_axis",
                            "sizeBy": mockdata.expected_variables[0],
                            "colorBy": mockdata.expected_variables[1],
                            "hideHistogram":"false",
                        "histogramBins":20,
                        "histogramStat":"count",
                        "showFilledHistogramDensity":True,
                        "showHistogramDensity":True,
                        "showHistogramMedian":True,
                        "xAxisHistogramHeight":"150",
                        "xAxisHistogramShow":True,
                        "yAxisHistogramHeight":"150",
                        "yAxisHistogramShow":True,
                        "showRegressionFit":True,
                        "showRegressionFullRange":True})
    
    expected_data_json = copy.deepcopy(mockdata.expected_data_json)
    expected_data_json["z"].update({'liver': [20.0, 40.0, 100.0, 85.0], 'brain': [13.0, 60.0, 85.0, 10.0]})
    #Testing with default options (if no xAxis or yAxis are defined, it gets the first column as xAxis and the rest of the samples as yAxis)
    data, conf, events, info, afterRender, canvas_function_call = get_plot_data(mockdata.html, mockdata.html.scatter2D, **custom_options)

    assert [expected_data_json, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_scatter2D_with_user_options(mockdata):
    #Testing with user-defined xAxis and yAxis
    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update({"regressionLine": True, "y_label": "custom_y_axis"})
    custom_options.update({"xAxis": [mockdata.expected_samples[1]], "yAxis": [mockdata.expected_samples[2]]})

    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({ "graphType": "Scatter2D", "yAxisTitle": "custom_y_axis"})
    expected_config.update({'xAxis': [mockdata.expected_samples[1]], 'yAxis': [mockdata.expected_samples[2]],                             
                            "showRegressionFit":True, "showRegressionFullRange":True})
    data, conf, events, info, afterRender, canvas_function_call = get_plot_data(mockdata.html, mockdata.html.scatter2D, **custom_options)
    assert [mockdata.expected_data_json, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_scatterbubble2D(mockdata):
    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update({"y_label": "custom_y_axis", "z_label": "custom_z_axis",
                            "upper_limit": 10, "lower_limit": 0, "ranges": 2})
    diff = (custom_options['upper_limit'] - custom_options['lower_limit']) / custom_options['ranges']

    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({"graphType": "ScatterBubble2D",
                            'xAxis': [mockdata.expected_variables[0]], 
                            'yAxis': [mockdata.expected_variables[1]], "yAxisTitle": "custom_y_axis",
                            'zAxis': [mockdata.expected_variables[2]], "zAxisTitle": "custom_z_axis",
                            'sizes': [ custom_options['lower_limit'] + n * diff for n in range(custom_options["ranges"])] })
    
    #Testing with default options
    data, conf, events, info, afterRender, canvas_function_call = get_plot_data(mockdata.html, mockdata.html.scatterbubble2D, **custom_options)
    assert [mockdata.expected_data_json, expected_config, False, False, []] == [data, conf, events, info, afterRender]
    
def test_scatterbubble2D_with_user_options(mockdata):
    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update({"y_label": "custom_y_axis", "z_label": "custom_z_axis",
                            "upper_limit": 10, "lower_limit": 0, "ranges": 2})
    custom_options.update({"xAxis": [mockdata.expected_variables[2]], 
                            "yAxis": [mockdata.expected_variables[1]],
                            "zAxis": [mockdata.expected_variables[0]]})
    diff = (custom_options['upper_limit'] - custom_options['lower_limit']) / custom_options['ranges']

    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({"graphType": "ScatterBubble2D",
                            'xAxis': [mockdata.expected_variables[2]], 
                            'yAxis': [mockdata.expected_variables[1]], "yAxisTitle": "custom_y_axis",
                            'zAxis': [mockdata.expected_variables[0]], "zAxisTitle": "custom_z_axis",
                            'sizes': [ custom_options['lower_limit'] + n * diff for n in range(custom_options["ranges"])] })
    
    #Testing with default options
    data, conf, events, info, afterRender, canvas_function_call = get_plot_data(mockdata.html, mockdata.html.scatterbubble2D, **custom_options)
    assert [mockdata.expected_data_json, expected_config, False, False, []] == [data, conf, events, info, afterRender]
    
def test_scatter3D(mockdata):
    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update({"y_label": "custom_y_axis", "z_label": "custom_z_axis",
                            "xAxis": [mockdata.expected_variables[2]], 
                            "yAxis": [mockdata.expected_variables[1]],
                            "zAxis": [mockdata.expected_variables[0]],
                            "pointSize": mockdata.expected_variables[0],
                            "colorScaleBy": mockdata.expected_variables[1],
                            "shapeBy": "nerv"})
    
    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({"graphType": "Scatter3D",
                            "sizeBy": mockdata.expected_variables[0],
                            "colorBy": mockdata.expected_variables[1],
                            "shapeBy": "nerv",
                            'xAxis': [mockdata.expected_variables[2]], 
                            'yAxis': [mockdata.expected_variables[1]], "yAxisTitle": "custom_y_axis",
                            'zAxis': [mockdata.expected_variables[0]], "zAxisTitle": "custom_z_axis"})
    
    expected_data_json = copy.deepcopy(mockdata.expected_data_json)
    expected_data_json["z"].update({'liver': [20.0, 40.0, 100.0, 85.0], 'brain': [13.0, 60.0, 85.0, 10.0]})
    data, conf, events, info, afterRender, canvas_function_call = get_plot_data(mockdata.html, mockdata.html.scatter3D, **custom_options)
    assert [expected_data_json, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_hexplot(mockdata):
    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update({"y_label": "custom_y_axis", "x_label": "custom_x_axis", "bins": 50})
    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({"graphType": "Scatter2D", "binplotShape": "hexagon", "binplotBins":"50",
                        "scatterType":"bin2d", "showScatterDensity": True,
                        'xAxis': [mockdata.expected_variables[0]], "xAxisTitle": "custom_x_axis",
                        'yAxis': [mockdata.expected_variables[1]], "yAxisTitle": "custom_y_axis"})

    data, conf, events, info, afterRender, canvas_function_call = get_plot_data(mockdata.html, mockdata.html.hexplot, **custom_options)

    print(conf)
    print(expected_config)
    assert [mockdata.expected_data_json, expected_config, False, False, []] == [data, conf, events, info, afterRender]


def test_radar(mockdata):
    custom_options = copy.deepcopy(mockdata.options)
    custom_options.update({"subtype": ["area"], #It could also be "bar", "stacked", "dot" or "line"
                        "show_factors": ["type", "-", "type2"]}) # "-" acts tells CanvasXpress to put a narrow blank space between the two factors 

    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({"graphType": "Circular", "circularType": "radar",
                            "ringGraphType": ["area"], 
                            "smpOverlays": ["type", "-", "type2"]})
    
    data, conf, events, info, afterRender, canvas_function_call = get_plot_data(mockdata.html, mockdata.html.radar, **custom_options)
    assert [mockdata.expected_data_json_transposed, expected_config, False, False, []] == [data, conf, events, info, afterRender]

def test_ridgeline(mockdata):
    custom_options = copy.deepcopy(mockdata.options)

    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({ "graphType": "Scatter2D", 
                                "colorBy":"Factor", "ridgeBy":"Factor", "graphType":"Scatter2D",
                            "hideHistogram":True, "histogramBins": "30", "ridgelineScale": 2,
                            "showFilledHistogramDensity":True, "showHistogramDensity":True})
    
    expected_data_json = copy.deepcopy(mockdata.expected_data_json_transposed)
    expected_data_json["y"]["smps"] = ["Sample"]
    expected_data_json["y"]["vars"] = [f"s{num}" for num in range(len(mockdata.expected_values)*len(mockdata.expected_values[0]))]
    expected_data_json["y"]["data"] = list(map(list, zip(*mockdata.expected_values)))
    expected_data_json["y"]["data"] = [[float(item)] for row in expected_data_json["y"]["data"] for item in row]
    expected_data_json["z"].update({"Factor":[ [variable]*len(mockdata.expected_values) for variable in mockdata.expected_variables]})
    expected_data_json["z"]["Factor"] = [item for pack in expected_data_json["z"]["Factor"] for item in pack]
    expected_data_json["x"] = mockdata.x_attrs
    
    data, conf, events, info, afterRender, canvas_function_call = get_plot_data(mockdata.html, mockdata.html.ridgeline, **custom_options)
    print(data)
    print(expected_data_json)
    
    assert [expected_data_json, expected_config, False, False, []] == [data, conf, events, info, afterRender]


def test_density(mockdata):
    custom_options = copy.deepcopy(mockdata.options)

    expected_config = copy.deepcopy(mockdata.config)
    expected_config.update({ "graphType": "Scatter2D", 
                                "hideHistogram":True,
                                'showHistogram': True,
                                "showFilledHistogramDensity":False,
                                "showHistogramDensity":True,
                                "showHistogramMedian":False})
    
    #expected_data_json = copy.deepcopy(mockdata.expected_data_json_transposed)
    #expected_data_json["y"]["smps"] = ["Sample"]
    #expected_data_json["y"]["vars"] = [f"s{num}" for num in range(len(mockdata.expected_values)*len(mockdata.expected_values[0]))]
    #expected_data_json["y"]["data"] = list(map(list, zip(*mockdata.expected_values)))
    #expected_data_json["y"]["data"] = [[float(item)] for row in expected_data_json["y"]["data"] for item in row]
    #expected_data_json["z"] = {"Factor":[ [sample]*len(mockdata.expected_values) for sample in mockdata.expected_samples]}
    #expected_data_json["z"]["Factor"] = [item for pack in expected_data_json["z"]["Factor"] for item in pack]
    #expected_data_json["x"] = mockdata.x_attrs
    
    data, conf, events, info, afterRender, canvas_function_call = get_plot_data(mockdata.html, mockdata.html.density, **custom_options)
    assert [mockdata.expected_data_json, expected_config, False, False, []] == [data, conf, events, info, afterRender]

@pytest.mark.skip(reason="NOT IMPLEMENTED")
def test_circular_genome(mockdata):
    print("TODO: implement")

#-------------------------------------------------------------------------------------
# CANVASXPRESS NETWORK PLOTTING METHODS
#-------------------------------------------------------------------------------------
def test_network(mockdata):
    user_options = copy.deepcopy(mockdata.options)
    user_options.update({
        "var_attr": [],
        "smp_attr": [],
        "add_header_row_names": False,
        "method": "cytoscape",
        "id": "graph_list",
        "reference_nodes": [],
        "group_nodes": {}
    })

    #Test the network input as a list of edges
    returned = mockdata.html.network(**user_options)
    assert '<div id="container_0"' in returned
    assert "model_0" in returned
    assert "cytoscape" in returned

    #Test the network input as a dict object and use the elgrapho method
    user_options.update({"id": "graph_dict", "method": "elgrapho"})
    returned2 = mockdata.html.network(**user_options)

    assert '<div id="container_1"' in returned2
    assert "model_1" in returned2
    assert "ElGrapho" in returned2

    #Test sigma method
    user_options.update({"id": "graph_dict", "method": "sigma"})
    returned3 = mockdata.html.network(**user_options)

    assert '<div id="container_2"' in returned3
    assert "model_2" in returned3
    assert "sigma" in returned3

def test_cytoscape_network(mockdata):
    user_options = copy.deepcopy(mockdata.options)
    user_options["reference_nodes"] = []
    user_options["group_nodes"] = {} 
    expected = {'nodes': [{'data': {'id': 'A'}}, {'data': {'id': 'B'}}, {'data': {'id': 'C'}}, {'data': {'id': 'D'}}, {'data': {'id': 'X'}}, {'data': {'id': 'Y'}}, {'data': {'id': 'Z'}}, {'data': {'id': 'W'}}], 
                'edges': [{'data': {'source': 'A', 'target': 'B'}}, {'data': {'source': 'A', 'target': 'X'}}, {'data': {'source': 'A', 'target': 'W'}}, {'data': {'source': 'B', 'target': 'C'}}, {'data': {'source': 'B', 'target': 'D'}}, {'data': {'source': 'C', 'target': 'D'}}, {'data': {'source': 'X', 'target': 'Y'}}, {'data': {'source': 'X', 'target': 'Z'}}, {'data': {'source': 'Y', 'target': 'Z'}}]}
    for node_attrs in expected["nodes"]:
        node_attrs["style"] = {'background-color': '#1f77b4'}
    returned = mockdata.html.cytoscape_network(user_options, mockdata.graph, [], [], [])
    assert expected, returned

def test_elgrapho_network(mockdata): 
    expected = {"nodes": [], "edges": [], "steps": 30} #This model will use the group_nodes funcion
    group_index = defaultdict(lambda: 0) 
    group_index.update({"A": 1, "B": 2, "C": 2, "D": 2, "X": 3, "Y":3, "Z":3})
    nodes_index = {'A':0, 'B':1, 'C':2, 'D':3, 'X':4, 'Y':5, 'Z':6, 'W':7} #It is basically converting nodes labels to an index format
    
    for node in mockdata.graph.nodes(): expected["nodes"].append({"group": group_index[node]})
    for e in mockdata.graph.edges: expected["edges"].append({"from": nodes_index[e[0]], "to": nodes_index[e[1]]})

    ##### Testing graph plotting preparation with group_nodes option (skipping layers options as it was already tested in the previous test)
    returned = mockdata.html.elgrapho_network(mockdata.options, mockdata.graph, [], mockdata.reference_nodes, mockdata.group_nodes)
    assert expected, returned

def test_sigma_network(mockdata):
    color_func = plt.get_cmap("tab10")
    custom_options = mockdata.options.copy()
    custom_options["group"] = "layer" #The layer of each node is defined in the setup graph.
    # Just to remind groups. Phen_layer = [W,B,Y], Pat_layer = [A,C,D,X,Z], but A is the reference node, so color_idx=1
    expected_model = {"nodes": [], "edges": []} #This model will use the group_nodes funcion
    expected_model2 = {"nodes": [], "edges": []} #This model will use the layers funcion

    colors_pos, colors_pos2 = defaultdict(lambda: 0), defaultdict(lambda: 0) #Nodes not in group_nodes/layers or reference nodes will have color index 0
    colors_pos.update({"A": 1, "B": 2, "C": 2, "D": 2, "X": 3, "Y":3, "Z":3})
    colors_pos2.update({"A": 1, "W": 2, "B": 2, "Y":2, "C": 3, "D": 3, "X": 3, "Z":3}) 

    random.seed(1)
    for node in mockdata.graph.nodes():
        x, y = random.randrange(1000), random.randrange(1000)
        data, data2 = {"id": node, "color": None, 'x': x, 'y': y, 'size': 1}, {"id": node, "color": None, 'x': x, 'y': y, 'size': 1}
        data["color"] = matplotlib.colors.rgb2hex(color_func(colors_pos[node]))
        data2["color"] = matplotlib.colors.rgb2hex(color_func(colors_pos2[node]))
        expected_model["nodes"].append(data)
        expected_model2["nodes"].append(data2)

    for i, e in enumerate(mockdata.graph.edges): 
        data = {"id": i, "source": e[0], "target": e[1], 'color': '#202020', 'size': 0.1}
        expected_model["edges"].append(data)
        expected_model2["edges"].append(data)
        
    ##### Testing graph plotting preparation with group_nodes option
    random.seed(1) #Reseting seed to get the same random numbers inside function call
    returned_model = mockdata.html.sigma_network(mockdata.options, mockdata.graph, [], mockdata.reference_nodes, mockdata.group_nodes)
    assert expected_model, returned_model
    
    ##### Testing graph plotting preparation with layers option
    random.seed(1)
    returned_model2 = mockdata.html.sigma_network(custom_options, mockdata.graph, mockdata.layers, mockdata.reference_nodes, {})
    assert expected_model2, returned_model2


##################################################################################
# EMBED FILES
###################################################################################

def test_embed_pdf(mockdata):
    pdf_from_file = os.path.join(DATA_TEST_PATH, "mock_pdf.pdf")
    returned = mockdata.html.embed_pdf(pdf_from_file)

    assert "data:application/pdf;base64," in returned
    assert "<embed" in returned
    assert "type=\"application/pdf\"" in returned

def test_embed_img(mockdata):
    tmp_image = BytesIO(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x02\x80\x00\x00\x01\xe0\x08\x06\x00\x00\x005\xd1\xdc\xe4\x00\x00\x009tEXtSoftware\x00Matplotlib version3.5.3, https://matplotlib.org/\xcd+\xb9\xd2\x00\x00\x00\tpHYs\x00\x00\x0fa\x00\x00\x0fa\x01\xa8?\xa7i\x00\x00:\xd0IDATx\x9c\xed\xddyx\x94\xf5\xa1\xb7\xf1\xefd\x0f\xd9 \x04\xc2\x92\x04\xc2\xbe$d\x01E(ZpAq\x03\x15\x04b\xad\xb6\xb6\xef\xb1\'\x01\x14\xb5\x8aV\x05\xb7X\xc5\x05\x08z\xf4\xb4G\xed9\x84MDp\x17\x17@\xa4\x88\x90\x85}_\x12\x08\x10\xc2\x92\xc9B&\xc9\xcc\xf3\xfe\xe1)\xa7VE\x96$\xbf\xc9<\xf7\xe7\xba\xe6\xba\x9a\x98\xc0\xd7)dn\x9f\xdfCpX\x96e\t\x00\x00\x00\xb6\xe1gz\x00\x00\x00\x00\x9a\x16\x01\x08\x00\x00`3\x04 \x00\x00\x80\xcd\x10\x80\x00\x00\x006C\x00\x02\x00\x00')
    image_from_file = os.path.join(DATA_TEST_PATH, "mock_img.png")

    #Testing with a file
    returned = mockdata.html.embed_img(image_from_file)
    assert "data:image/png;base64," in returned
    assert "<img" in returned

    #Testing with a bytes object
    returned = mockdata.html.embed_img(tmp_image, bytesIO=True)
    assert "data:image/png;base64,", returned
    assert "<img" in returned

################################################################################
# TEST FOR STATIC PLOTTING METHOD(S)
################################################################################

def test_static_plot_main(mockdata):
    plotting_function=  lambda data, plotter_list: plotter_list["sns"].scatterplot(data=data, x='liver', y='brain', hue='type', size='cerebellum')

    user_options = copy.deepcopy(mockdata.options)
    user_options.update({"plotting_function": plotting_function, "theme": "ggplot"})

    returned = mockdata.html.static_plot_main(**user_options)
    assert "data:image/png;base64," in returned
    assert "<img" in returned


################################################################################
# TESTS FOR UTILS METHODS
################################################################################

def test_get_color_palette(mockdata):
    obj_result = mockdata.html.get_color_palette(5)
    cls_result = Py_report_html.get_color_palette(5)
    expected = [(1.0, 0.0, 0.16, 1.0), (1.0, 0.918918918918919, 0.0, 1.0), (0.0, 1.0, 0.0, 1.0), (0.0, 0.9239130434782604, 1.0, 1.0), (0.16304347826086973, 0.0, 1.0, 1.0)]
    
    assert obj_result == expected
    assert cls_result == expected


def test_make_html_list(mockdata):
    content = ["A", "B", "C", "D", "E"]
    levels = [1, 2, 3, 3, 2]
    types = ["ul", "ol", "ul", "ul", "ol"]

    #Testing when no list_type nor depth level are defined. Default is 'ul' and only depth level 1
    returned = mockdata.html.make_html_list(content)
    expected = '<ul>\n<li>A</li>\n<li>B</li>\n<li>C</li>\n<li>D</li>\n<li>E</li>\n</ul>\n'
    assert returned, expected
    #Changing the default list_type to 'ol'
    returned = mockdata.html.make_html_list(content, default_type="ol")
    expected = '<ol>\n<li>A</li>\n<li>B</li>\n<li>C</li>\n<li>D</li>\n<li>E</li>\n</ol>\n'
    assert returned, expected

    #Testing when no list_type is defined. Default is 'ul'
    returned = mockdata.html.make_html_list(content, levels)
    expected = '<ul>\n<li>A</li>\n<ul>\n<li>B</li>\n<ul>\n<li>C</li>\n<li>D</li>\n</ul>\n<li>E</li>\n</ul>\n</ul>\n'
    assert returned, expected
    #Changing the default list_type to 'ol'
    returned = mockdata.html.make_html_list(content, levels, default_type="ol")
    expected = '<ol>\n<li>A</li>\n<ol>\n<li>B</li>\n<ol>\n<li>C</li>\n<li>D</li>\n</ol>\n<li>E</li>\n</ol>\n</ol>\n'
    assert returned, expected

    #Testing when depth level and list type are defined for each element
    returned = mockdata.html.make_html_list(content, levels, types)
    expected = '<ul>\n<li>A</li>\n<ol>\n<li>B</li>\n<ul>\n<li>C</li>\n<li>D</li>\n</ul>\n<li>E</li>\n</ol>\n</ul>\n'
    assert returned, expected

    #EDGE CASE BY AEM
    content = ["A", "B", "C", "D", "E", "F", "G", "H"]
    levels = [1, 2, 3, 1, 2, 3, 1, 3]
    returned = mockdata.html.make_html_list(content, levels)
    expected = ("<ul>\n<li>A</li>\n<ul>\n<li>B</li>\n<ul>\n<li>C</li>\n</ul>\n</ul>\n<li>D</li>\n<ul>\n<li>E</li>\n<ul>\n"+
                "<li>F</li>\n</ul>\n</ul>\n<li>G</li>\n<ul>\n<ul>\n<li>H</li>\n</ul>\n</ul>\n</ul>\n")

def test_prepare_standard_triplet_list(mockdata):
    content = ["A", "B"]
    levels = [1, 2]
    types = ["ul", "ol"]
    
    #Testing when no list_type nor depth level are defined. Default is 'ul' and only depth level 1
    returned = mockdata.html._prepare_standard_triplet_list(content)
    expected = [("A", 1, "ul"), ("B", 1, "ul")]
    assert returned == expected

    #Testing when no list_type is defined. Default is 'ul'
    returned = mockdata.html._prepare_standard_triplet_list(content, levels)
    expected = [("A", 1, "ul"), ("B", 2, "ul")]
    assert returned == expected

    #Testing when depth level and list type are defined for each element
    returned = mockdata.html._prepare_standard_triplet_list(content, levels, types)
    expected = [("A", 1, "ul"), ("B", 2, "ol")]
    assert returned == expected

################################################################################
# TESTS FOR MENU, CLICKABLE ITEMS AND HEADER INDEX METHODS
################################################################################

def test_create_header_index(mockdata):
    ids =     [ 1,   2,   3,   4,   5 ]
    texts =   ["a", "b", "c", "d", "e"]
    hlevels = [ 1,   2,   3,   1,   3 ]
    headers = [list(sublist) for sublist in zip(ids, texts, hlevels)]

    mockdata.html.header_index = True
    mockdata.html.headers = headers

    #Testing as contents list
    mockdata.html.type_index = "contents_list"
    returned = mockdata.html.create_header_index()
    expected = ("<h1>Table of contents</h1>\n<div  >\n<ul>\n<li><a href=#1>a</a></li>\n<ul>\n<li><a href=#2>"+
                    "b</a></li>\n<ul>\n<li><a href=#3>c</a></li>\n</ul>\n</ul>\n<li><a href=#4>d</a></li>\n<ul>\n<ul>\n<li>"+
                    "<a href=#5>e</a></li>\n</ul>\n</ul>\n</ul>\n</div>\n")
    assert returned, expected

    #Testing as menu
    mockdata.html.type_index = "menu"
    returned = mockdata.html.create_header_index()
    expected = ("\n<div id=\"floating-menu\" >\n<ul>\n<li><a href=#1>a</a></li>\n<li><a href=#4>d</a></li>\n</ul>\n</ul>\n</div>\n")
    assert returned, expected