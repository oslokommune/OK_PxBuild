# PxMetadata

 Description: Outer class

 - dataset(*) ND

    Description: Payload

     - tableId(*) type: string

        Description: example: '07459' To be used as id in PxWeb Url

     - storedDecimals type: integer

        Description: How many decimals should be stored in the PxFile. Default is the max number of decimals shown.

     - statisticsId type: string

        Description: Id of group of tables in the registry of statistics. example: '8765'

     - dataFile type: string

        Description: TODO: Er dette en filsti eller en url. required? Adress to the parquet-file with datadata

     - baseTitle(*) ND

        Description: Text to which tableid is prefixed and _by_ variable list is appended. Is used for the CONTENTS keyword. example: no Utenrikshandel med varer

     - searchKeywords ND

        Description: Array of keywords by language for search. Is used for the SYNONYMS keyword. example:'{en: [External trade, export]}'

     - notes type:  [Notes](#notes)

     - cellNotes type: array

         - items type:  [CellNote](#cellnote)

     - dataNoteCells type: array

        Description: Data notes on cells. Each entry gives one DATANOTECELL, with the value labels in STUB/HEADING order. An absent field gives no line.

         - items type:  [DataNoteCell](#datanotecell)

     - stubOrder type: array

        Description: The dimension codes in STUB, in order. The other dimensions go to HEADING: codedDimensions, then dimensions, then the contents variable, then time. Omit it to keep the default layout. An empty list, an unknown code, a code given twice, or a timeDimension.axis that disagrees is an error.

         - items type: string

     - timeDimension(*) ND

         - columnName type: string

            Description: name of column in dataset

         - timePeriodFormat type: string

            Description: example: yyyy

         - label type:  [StringByLanguage](#stringbylanguage)

         - valueNotes type:  [ValueNotes](#valuenotes)

            Description: Notes on single periods, keyed by period. Each note gives VALUENOTE("<time variable>","<period>"), or VALUENOTEX when isMandatory. A period that is not in the data is an error.

     - codedDimensions type: array

        Description: Also known as classification variables

         - items type:  [CodedDimension](#codeddimension)

     - dimensions type: array

        Description: Uncoded dimensions: no pxcodes, the values are taken from the data

         - items type:  [Dimension](#dimension)

     - measurements(*) type: array

        Description: Also known as content variables

         - items type:  [Measurement](#measurement)

     - metaId type: array

        Description: For MetaId keyword

         - items type: string

     - rowMissing type: string default: .

        Description: Value to insert in data when row is missing.

     - cellMissing type: string default: .

        Description: Value to insert in data when cell is missing.

     - officialStatistics type: boolean

        Description: OFFICIAL-STATISTICS. true gives YES, false gives NO, and an absent field gives no line.

     - copyright type: boolean

        Description: COPYRIGHT. true gives YES, false gives NO, and an absent field gives no line.

     - survey type:  [StringByLanguage](#stringbylanguage)

        Description: SURVEY, per language and without subkey: the name of the survey the statistics are based on. An absent field gives no line.

     - firstPublished type: string

        Description: The date when the data cube was first published in the format CCYYMMDD hh:mm

     - attributes type: array

         - items ND

             - columnName type: string

                Description: name of column in dataset

             - code type: string

                Description: the code of the measurement

             - codelistId type: string

                Description: A Link to a PxCodes document

# CodedDimension



 - columnName(*) type: string

    Description: name of column in dataset

 - code type: string

    Description: the code of the dimention( aka variable). Defaults to columName if missing

 - isGeoVariableType type: boolean default: False

    Description: Geo variable or not

 - codelistId(*) type: string

    Description: A Link to a PxCodes document

 - labelConstructionOption type: string default: text

    Description: Construct label for codelist entry as text or code or text then code or code then text

 - label type:  [StringByLanguage](#stringbylanguage)

 - doublecolumn type: boolean default: False

    Description: Applies only to some of the file-export formats. See DOUBLECOLUMN-keyword

 - notes type:  [Notes](#notes)

    Description: Notes on the dimension itself. Notes on single values of a coded dimension are read from notes on the valueitems in pxcodes; a valueNotes field on a coded dimension is not read.

 - metaId type: array

    Description: For MetaId keyword

     - items type: string

# Dimension

 Description: Uncoded dimension. The values are the distinct values in the data column, and each value is its own label unless valueLabels has one.

 - columnName(*) type: string

    Description: name of column in dataset

 - code type: string

    Description: the code of the dimension (aka variable). Defaults to columnName if missing

 - isGeoVariableType type: boolean default: False

    Description: Not used for uncoded dimensions: their VARIABLE-TYPE is always N

 - labelConstructionOption type: string default: text

    Description: Construct label for dimension entries as text or code or text then code or code then text

 - label type:  [StringByLanguage](#stringbylanguage)

 - eliminationPossible type: boolean default: False

 - eliminationCode type: string

    Description: The value used for ELIMINATION. Must be one of the values in the data.

 - valueOrder type: string

    Description: How the values are ordered in VALUES: alphabetical (default), data (order of first appearance) or explicit (the list in explicitValues).

 - explicitValues type: array

    Description: The value order when valueOrder is explicit. Must name exactly the values in the data.

     - items type: string

 - totalFirst type: boolean default: False

    Description: Move eliminationCode to the front of VALUES after the order above is applied.

 - doublecolumn type: boolean default: False

 - notes type:  [Notes](#notes)

    Description: Notes on the dimension itself.

 - valueNotes type:  [ValueNotes](#valuenotes)

    Description: Notes on single values, keyed by value. Each note gives VALUENOTE("<dimension>","<value>"), or VALUENOTEX when isMandatory. A value that is not in the data is an error.

 - valueLabels type: object

    Description: Labels for the values per language, keyed by value. Example: {"Kvinner": {"en": "Females"}}. Without a label in a language, the value itself is the label. The order of the values is the same in every language, and CODES is not written. A value that is not in the data is an error, and so are two values with the same label in a language.

     - additionalProperties type:  [StringByLanguage](#stringbylanguage)

 - metaId type: array

    Description: For MetaId keyword

     - items type: string

# Measurement



 - columnName(*) type: string

    Description: name of column in dataset

 - code type: string

    Description: the code of the measurement. Defaults to columName if missing

 - label(*) type:  [StringByLanguage](#stringbylanguage)

 - showDecimals(*) type: integer

    Description: number of decimal to use in output

 - priceType type: string

    Description: Empty if not a price

 - isSeasonallyAdjusted type: boolean default: False

 - isWorkingdaysAdjusted type: boolean default: False

 - aggregationAllowed(*) type: boolean

    Description: Is it meaningfull to sum this measurement

 - basePeriod ND

    Description: For index example: '1. kvartal 2010'

 - referencePeriod ND

    Description: Text with information on the reference period for the statistics. Emitted as REFPERIOD("<measurement label>"), one per measurement. The keyword is AllContent: if one measurement has it, all should. The build does not check that (only Validate does), so the caller sends it for all measurements or none.

 - rank ND

    Description: Sort order for measurement in dimension, document order is default

 - unitOfMeasure(*) ND

    Description: Text including unit multiplier

 - notes type:  [Notes](#notes)

 - metaId type: array

    Description: For MetaId keyword

     - items type: string

# CellNote

 Description: Note on a cell/subcube

 - attachment(*) type: array

    Description: Attaches the text on a point/subcube of the cube. The array has one or zero entries for each dimension. No entry for a dimension means everything.

     - items ND

         - dimensionCode(*) type: string

            Description: The code of the dimension (found in config for time and measure)

         - valueCode(*) type: string

            Description: The code of the Value

 - text(*) type:  [StringByLanguage](#stringbylanguage)

 - isMandatory(*) type: boolean

# DataNoteCell

 Description: Data note on a cell/subcube, emitted as DATANOTECELL. The attachment has the same form as for CellNote and is converted the same way: the codes become value labels in STUB/HEADING order, and a dimension without an entry gives "*". Unlike CellNote, a dimensionCode or valueCode that is not in the table is an error, and so are a dimension given twice in one attachment and two entries for the same cells.

 - attachment(*) type: array

    Description: One or zero entries for each dimension. No entry for a dimension means all its values.

     - items ND

         - dimensionCode(*) type: string

            Description: The code of the dimension: code (or columnName) for coded and uncoded dimensions, and timevariableCode and contvariableCode from config for time and measure

         - valueCode(*) type: string

            Description: The code of the value: the code in pxcodes for a coded dimension, the value for an uncoded dimension, the period for time, and the measurement code (code, or columnName) for measure

 - text(*) type:  [StringByLanguage](#stringbylanguage)

    Description: The note shown with the figure, e.g. "*"

# ValueNotes

 Description: Notes on single values of a dimension. The key is the value (the period for time), the entry is a list of notes. Example: {"2024": [{"text": {"en": "Break in the series."}, "isMandatory": false}]}

 - additionalProperties type:  [Notes](#notes)

# Notes



 - items type:  [Note](#note)

# Note



 - text(*) type:  [StringByLanguage](#stringbylanguage)

 - isMandatory(*) type: boolean

# StringByLanguage



