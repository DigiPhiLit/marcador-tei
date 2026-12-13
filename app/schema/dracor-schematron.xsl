<?xml version="1.0" standalone="yes"?>
<axsl:stylesheet xmlns:axsl="http://www.w3.org/1999/XSL/Transform" xmlns:sch="http://www.ascc.net/xml/schematron" xmlns:iso="http://purl.oclc.org/dsdl/schematron" xmlns:tei="http://www.tei-c.org/ns/1.0" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:rng="http://relaxng.org/ns/structure/1.0" xmlns:rna="http://relaxng.org/ns/compatibility/annotations/1.0" xmlns:sch1x="http://www.ascc.net/xml/schematron" version="1.0"><!--Implementers: please note that overriding process-prolog or process-root is 
    the preferred method for meta-stylesheets to use where possible. -->
<axsl:param name="archiveDirParameter"/><axsl:param name="archiveNameParameter"/><axsl:param name="fileNameParameter"/><axsl:param name="fileDirParameter"/>

<!--PHASES-->


<!--PROLOG-->
<axsl:output xmlns:schold="http://www.ascc.net/xml/schematron" xmlns:svrl="http://purl.oclc.org/dsdl/svrl" method="xml" omit-xml-declaration="no" standalone="yes" indent="yes"/>

<!--KEYS-->


<!--DEFAULT RULES-->


<!--MODE: SCHEMATRON-SELECT-FULL-PATH-->
<!--This mode can be used to generate an ugly though full XPath for locators-->
<axsl:template match="*" mode="schematron-select-full-path"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:template>

<!--MODE: SCHEMATRON-FULL-PATH-->
<!--This mode can be used to generate an ugly though full XPath for locators-->
<axsl:template match="*" mode="schematron-get-full-path"><axsl:apply-templates select="parent::*" mode="schematron-get-full-path"/><axsl:text>/</axsl:text><axsl:choose><axsl:when test="namespace-uri()=''"><axsl:value-of select="name()"/><axsl:variable name="p_1" select="1+    count(preceding-sibling::*[name()=name(current())])"/><axsl:if test="$p_1&gt;1 or following-sibling::*[name()=name(current())]">[<axsl:value-of select="$p_1"/>]</axsl:if></axsl:when><axsl:otherwise><axsl:text>*[local-name()='</axsl:text><axsl:value-of select="local-name()"/><axsl:text>' and namespace-uri()='</axsl:text><axsl:value-of select="namespace-uri()"/><axsl:text>']</axsl:text><axsl:variable name="p_2" select="1+   count(preceding-sibling::*[local-name()=local-name(current())])"/><axsl:if test="$p_2&gt;1 or following-sibling::*[local-name()=local-name(current())]">[<axsl:value-of select="$p_2"/>]</axsl:if></axsl:otherwise></axsl:choose></axsl:template><axsl:template match="@*" mode="schematron-get-full-path"><axsl:text>/</axsl:text><axsl:choose><axsl:when test="namespace-uri()=''">@<axsl:value-of select="name()"/></axsl:when><axsl:otherwise><axsl:text>@*[local-name()='</axsl:text><axsl:value-of select="local-name()"/><axsl:text>' and namespace-uri()='</axsl:text><axsl:value-of select="namespace-uri()"/><axsl:text>']</axsl:text></axsl:otherwise></axsl:choose></axsl:template>

<!--MODE: SCHEMATRON-FULL-PATH-2-->
<!--This mode can be used to generate prefixed XPath for humans-->
<axsl:template match="node() | @*" mode="schematron-get-full-path-2"><axsl:for-each select="ancestor-or-self::*"><axsl:text>/</axsl:text><axsl:value-of select="name(.)"/><axsl:if test="preceding-sibling::*[name(.)=name(current())]"><axsl:text>[</axsl:text><axsl:value-of select="count(preceding-sibling::*[name(.)=name(current())])+1"/><axsl:text>]</axsl:text></axsl:if></axsl:for-each><axsl:if test="not(self::*)"><axsl:text/>/@<axsl:value-of select="name(.)"/></axsl:if></axsl:template>

<!--MODE: GENERATE-ID-FROM-PATH -->
<axsl:template match="/" mode="generate-id-from-path"/><axsl:template match="text()" mode="generate-id-from-path"><axsl:apply-templates select="parent::*" mode="generate-id-from-path"/><axsl:value-of select="concat('.text-', 1+count(preceding-sibling::text()), '-')"/></axsl:template><axsl:template match="comment()" mode="generate-id-from-path"><axsl:apply-templates select="parent::*" mode="generate-id-from-path"/><axsl:value-of select="concat('.comment-', 1+count(preceding-sibling::comment()), '-')"/></axsl:template><axsl:template match="processing-instruction()" mode="generate-id-from-path"><axsl:apply-templates select="parent::*" mode="generate-id-from-path"/><axsl:value-of select="concat('.processing-instruction-', 1+count(preceding-sibling::processing-instruction()), '-')"/></axsl:template><axsl:template match="@*" mode="generate-id-from-path"><axsl:apply-templates select="parent::*" mode="generate-id-from-path"/><axsl:value-of select="concat('.@', name())"/></axsl:template><axsl:template match="*" mode="generate-id-from-path" priority="-0.5"><axsl:apply-templates select="parent::*" mode="generate-id-from-path"/><axsl:text>.</axsl:text><axsl:value-of select="concat('.',name(),'-',1+count(preceding-sibling::*[name()=name(current())]),'-')"/></axsl:template><!--MODE: SCHEMATRON-FULL-PATH-3-->
<!--This mode can be used to generate prefixed XPath for humans 
	(Top-level element has index)-->
<axsl:template match="node() | @*" mode="schematron-get-full-path-3"><axsl:for-each select="ancestor-or-self::*"><axsl:text>/</axsl:text><axsl:value-of select="name(.)"/><axsl:if test="parent::*"><axsl:text>[</axsl:text><axsl:value-of select="count(preceding-sibling::*[name(.)=name(current())])+1"/><axsl:text>]</axsl:text></axsl:if></axsl:for-each><axsl:if test="not(self::*)"><axsl:text/>/@<axsl:value-of select="name(.)"/></axsl:if></axsl:template>

<!--MODE: GENERATE-ID-2 -->
<axsl:template match="/" mode="generate-id-2">U</axsl:template><axsl:template match="*" mode="generate-id-2" priority="2"><axsl:text>U</axsl:text><axsl:number level="multiple" count="*"/></axsl:template><axsl:template match="node()" mode="generate-id-2"><axsl:text>U.</axsl:text><axsl:number level="multiple" count="*"/><axsl:text>n</axsl:text><axsl:number count="node()"/></axsl:template><axsl:template match="@*" mode="generate-id-2"><axsl:text>U.</axsl:text><axsl:number level="multiple" count="*"/><axsl:text>_</axsl:text><axsl:value-of select="string-length(local-name(.))"/><axsl:text>_</axsl:text><axsl:value-of select="translate(name(),':','.')"/></axsl:template><!--Strip characters--><axsl:template match="text()" priority="-1"/>

<!--SCHEMA METADATA-->
<axsl:template match="/"><svrl:schematron-output xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" title="ISO Schematron rules" schemaVersion=""><axsl:comment><axsl:value-of select="$archiveDirParameter"/>   
		 <axsl:value-of select="$archiveNameParameter"/>  
		 <axsl:value-of select="$fileNameParameter"/>  
		 <axsl:value-of select="$fileDirParameter"/></axsl:comment><svrl:ns-prefix-in-attribute-values uri="http://www.tei-c.org/ns/1.0" prefix="tei"/><svrl:ns-prefix-in-attribute-values uri="http://www.w3.org/2001/XMLSchema" prefix="xs"/><svrl:ns-prefix-in-attribute-values uri="http://relaxng.org/ns/structure/1.0" prefix="rng"/><svrl:ns-prefix-in-attribute-values uri="http://relaxng.org/ns/compatibility/annotations/1.0" prefix="rna"/><svrl:ns-prefix-in-attribute-values uri="http://purl.oclc.org/dsdl/schematron" prefix="sch"/><svrl:ns-prefix-in-attribute-values uri="http://www.ascc.net/xml/schematron" prefix="sch1x"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-CMC_generatedBy_within_post-1</axsl:attribute><axsl:attribute name="name">schematron-constraint-CMC_generatedBy_within_post-1</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M7"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-att-datable-w3c-when-2</axsl:attribute><axsl:attribute name="name">schematron-constraint-att-datable-w3c-when-2</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M8"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-att-datable-w3c-from-3</axsl:attribute><axsl:attribute name="name">schematron-constraint-att-datable-w3c-from-3</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M9"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-att-datable-w3c-to-4</axsl:attribute><axsl:attribute name="name">schematron-constraint-att-datable-w3c-to-4</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M10"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-only_1_ODD_source-5</axsl:attribute><axsl:attribute name="name">schematron-constraint-only_1_ODD_source-5</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M11"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-targetLang-6</axsl:attribute><axsl:attribute name="name">schematron-constraint-targetLang-6</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M12"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-spanTo-points-to-following-7</axsl:attribute><axsl:attribute name="name">schematron-constraint-spanTo-points-to-following-7</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M13"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-schemeVersionRequiresScheme-8</axsl:attribute><axsl:attribute name="name">schematron-constraint-schemeVersionRequiresScheme-8</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M14"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-subtypeTyped-9</axsl:attribute><axsl:attribute name="name">schematron-constraint-subtypeTyped-9</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M15"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-calendar_attr_on_empty_element-10</axsl:attribute><axsl:attribute name="name">schematron-constraint-calendar_attr_on_empty_element-10</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M16"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-abstractModel-structure-p-in-ab-or-p-11</axsl:attribute><axsl:attribute name="name">schematron-constraint-abstractModel-structure-p-in-ab-or-p-11</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M17"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-abstractModel-structure-p-in-l-12</axsl:attribute><axsl:attribute name="name">schematron-constraint-abstractModel-structure-p-in-l-12</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M18"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-deprecationInfo-only-in-deprecated-13</axsl:attribute><axsl:attribute name="name">schematron-constraint-deprecationInfo-only-in-deprecated-13</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M19"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-rt-target-not-span-14</axsl:attribute><axsl:attribute name="name">schematron-constraint-rt-target-not-span-14</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M20"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-rt-from-15</axsl:attribute><axsl:attribute name="name">schematron-constraint-rt-from-15</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M21"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-rt-to-16</axsl:attribute><axsl:attribute name="name">schematron-constraint-rt-to-16</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M22"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-ptrAtts-17</axsl:attribute><axsl:attribute name="name">schematron-constraint-ptrAtts-17</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M23"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-refAtts-18</axsl:attribute><axsl:attribute name="name">schematron-constraint-refAtts-18</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M24"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-gloss-list-must-have-labels-19</axsl:attribute><axsl:attribute name="name">schematron-constraint-gloss-list-must-have-labels-19</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M25"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-targetorcontent1-20</axsl:attribute><axsl:attribute name="name">schematron-constraint-targetorcontent1-20</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M26"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-antilabe-part-sequence-21</axsl:attribute><axsl:attribute name="name">schematron-constraint-antilabe-part-sequence-21</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M27"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-antilabe-part-sequence-22</axsl:attribute><axsl:attribute name="name">schematron-constraint-antilabe-part-sequence-22</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M28"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-antilabe-part-sequence-23</axsl:attribute><axsl:attribute name="name">schematron-constraint-antilabe-part-sequence-23</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M29"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-abstractModel-structure-l-in-l-24</axsl:attribute><axsl:attribute name="name">schematron-constraint-abstractModel-structure-l-in-l-24</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M30"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-atleast1oflggapl-25</axsl:attribute><axsl:attribute name="name">schematron-constraint-atleast1oflggapl-25</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M31"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-abstractModel-structure-lg-in-l-26</axsl:attribute><axsl:attribute name="name">schematron-constraint-abstractModel-structure-lg-in-l-26</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M32"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-network_sp_with_who_attr-27</axsl:attribute><axsl:attribute name="name">schematron-constraint-network_sp_with_who_attr-27</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M33"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-network_unlinked_sp-28</axsl:attribute><axsl:attribute name="name">schematron-constraint-network_unlinked_sp-28</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M34"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-play_sub_title-29</axsl:attribute><axsl:attribute name="name">schematron-constraint-play_sub_title-29</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M35"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-corpus_xml_corpus_name-30</axsl:attribute><axsl:attribute name="name">schematron-constraint-corpus_xml_corpus_name-30</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M36"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-corpus_xml_corpus_name_syntax-31</axsl:attribute><axsl:attribute name="name">schematron-constraint-corpus_xml_corpus_name_syntax-31</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M37"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-corpus_xml_repository_url-32</axsl:attribute><axsl:attribute name="name">schematron-constraint-corpus_xml_repository_url-32</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M38"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-corpus_xml_deprecation-33</axsl:attribute><axsl:attribute name="name">schematron-constraint-corpus_xml_deprecation-33</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M39"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-idno_wikidata_qid-34</axsl:attribute><axsl:attribute name="name">schematron-constraint-idno_wikidata_qid-34</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M40"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-licence_target_url-35</axsl:attribute><axsl:attribute name="name">schematron-constraint-licence_target_url-35</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M41"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-digital_original_source_in_sourceDesc-36</axsl:attribute><axsl:attribute name="name">schematron-constraint-digital_original_source_in_sourceDesc-36</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M42"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-sources_count_and_nesting-37</axsl:attribute><axsl:attribute name="name">schematron-constraint-sources_count_and_nesting-37</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M43"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-digital_source_use_ref-38</axsl:attribute><axsl:attribute name="name">schematron-constraint-digital_source_use_ref-38</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M44"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-digital_source_availability-39</axsl:attribute><axsl:attribute name="name">schematron-constraint-digital_source_availability-39</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M45"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-quotationContents-40</axsl:attribute><axsl:attribute name="name">schematron-constraint-quotationContents-40</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M46"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-citestructure-outer-match-41</axsl:attribute><axsl:attribute name="name">schematron-constraint-citestructure-outer-match-41</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M47"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-citestructure-inner-match-42</axsl:attribute><axsl:attribute name="name">schematron-constraint-citestructure-inner-match-42</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M48"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-xml_model_or_type_dracor_on_root_tei_element-43</axsl:attribute><axsl:attribute name="name">schematron-constraint-xml_model_or_type_dracor_on_root_tei_element-43</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M49"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-valid_dracor_ids_on_root_tei_element-44</axsl:attribute><axsl:attribute name="name">schematron-constraint-valid_dracor_ids_on_root_tei_element-44</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M50"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-no_empty_content_bearing_elements-45</axsl:attribute><axsl:attribute name="name">schematron-constraint-no_empty_content_bearing_elements-45</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M51"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-no_empty_content_bearing_elements-46</axsl:attribute><axsl:attribute name="name">schematron-constraint-no_empty_content_bearing_elements-46</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M52"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-no_empty_content_bearing_elements-47</axsl:attribute><axsl:attribute name="name">schematron-constraint-no_empty_content_bearing_elements-47</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M53"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-network_check_basic_play_structure_sp-48</axsl:attribute><axsl:attribute name="name">schematron-constraint-network_check_basic_play_structure_sp-48</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M54"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-network_play_without_speaking_characters-49</axsl:attribute><axsl:attribute name="name">schematron-constraint-network_play_without_speaking_characters-49</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M55"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-abstractModel-structure-div-in-l-50</axsl:attribute><axsl:attribute name="name">schematron-constraint-abstractModel-structure-div-in-l-50</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M56"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-abstractModel-structure-div-in-ab-or-p-51</axsl:attribute><axsl:attribute name="name">schematron-constraint-abstractModel-structure-div-in-ab-or-p-51</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M57"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-linkTargets3-52</axsl:attribute><axsl:attribute name="name">schematron-constraint-linkTargets3-52</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M58"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-abstractModel-structure-ab-in-l-53</axsl:attribute><axsl:attribute name="name">schematron-constraint-abstractModel-structure-ab-in-l-53</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M59"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-joinTargets3-54</axsl:attribute><axsl:attribute name="name">schematron-constraint-joinTargets3-54</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M60"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-deprecate-standoff-wikidata-55</axsl:attribute><axsl:attribute name="name">schematron-constraint-deprecate-standoff-wikidata-55</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M61"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-deprecate-standoff-events-56</axsl:attribute><axsl:attribute name="name">schematron-constraint-deprecate-standoff-events-56</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M62"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-person_ana_wikidata_deprecation-57</axsl:attribute><axsl:attribute name="name">schematron-constraint-person_ana_wikidata_deprecation-57</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M63"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-person_sex-58</axsl:attribute><axsl:attribute name="name">schematron-constraint-person_sex-58</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M64"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-personGrp_ana_wikidata_deprecation-59</axsl:attribute><axsl:attribute name="name">schematron-constraint-personGrp_ana_wikidata_deprecation-59</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M65"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-personGrp_sex-60</axsl:attribute><axsl:attribute name="name">schematron-constraint-personGrp_sex-60</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M66"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-ref-or-key-or-name-61</axsl:attribute><axsl:attribute name="name">schematron-constraint-ref-or-key-or-name-61</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M67"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-active-mutual-62</axsl:attribute><axsl:attribute name="name">schematron-constraint-active-mutual-62</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M68"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-active-passive-63</axsl:attribute><axsl:attribute name="name">schematron-constraint-active-passive-63</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M69"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-particdesc_person_id-64</axsl:attribute><axsl:attribute name="name">schematron-constraint-particdesc_person_id-64</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M70"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-particdesc_person_id_format-65</axsl:attribute><axsl:attribute name="name">schematron-constraint-particdesc_person_id_format-65</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M71"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-noNestedS-66</axsl:attribute><axsl:attribute name="name">schematron-constraint-noNestedS-66</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M72"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-target-from-67</axsl:attribute><axsl:attribute name="name">schematron-constraint-target-from-67</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M73"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-targetto-68</axsl:attribute><axsl:attribute name="name">schematron-constraint-targetto-68</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M74"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-tonotfrom-69</axsl:attribute><axsl:attribute name="name">schematron-constraint-tonotfrom-69</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M75"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-tofrom-70</axsl:attribute><axsl:attribute name="name">schematron-constraint-tofrom-70</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M76"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-addSpan-requires-spanTo-71</axsl:attribute><axsl:attribute name="name">schematron-constraint-addSpan-requires-spanTo-71</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M77"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-damageSpan-requires-spanTo-73</axsl:attribute><axsl:attribute name="name">schematron-constraint-damageSpan-requires-spanTo-73</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M78"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-delSpan-requires-spanTo-75</axsl:attribute><axsl:attribute name="name">schematron-constraint-delSpan-requires-spanTo-75</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M79"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-play_id-77</axsl:attribute><axsl:attribute name="name">schematron-constraint-play_id-77</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M80"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-play_wikidata_id-78</axsl:attribute><axsl:attribute name="name">schematron-constraint-play_wikidata_id-78</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M81"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-play_title-79</axsl:attribute><axsl:attribute name="name">schematron-constraint-play_title-79</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M82"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-play_subtitle-80</axsl:attribute><axsl:attribute name="name">schematron-constraint-play_subtitle-80</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M83"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-play_year_written-81</axsl:attribute><axsl:attribute name="name">schematron-constraint-play_year_written-81</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M84"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-play_year_printed-82</axsl:attribute><axsl:attribute name="name">schematron-constraint-play_year_printed-82</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M85"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-play_segments-83</axsl:attribute><axsl:attribute name="name">schematron-constraint-play_segments-83</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M86"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-encoding-hint_play_wikidata_id-84</axsl:attribute><axsl:attribute name="name">schematron-constraint-encoding-hint_play_wikidata_id-84</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M87"/><svrl:active-pattern><axsl:attribute name="id">schematron-constraint-character_wikidata_id-85</axsl:attribute><axsl:attribute name="name">schematron-constraint-character_wikidata_id-85</axsl:attribute><axsl:apply-templates/></svrl:active-pattern><axsl:apply-templates select="/" mode="M88"/></svrl:schematron-output></axsl:template>

<!--SCHEMATRON PATTERNS-->
<svrl:text xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron">ISO Schematron rules</svrl:text>

<!--PATTERN schematron-constraint-CMC_generatedBy_within_post-1-->


	<!--RULE -->
<axsl:template match="tei:*[@generatedBy]" priority="1000" mode="M7"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:*[@generatedBy]"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="ancestor-or-self::tei:post"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="ancestor-or-self::tei:post"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>The @generatedBy attribute is for use within a &lt;post&gt; element.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M7"/></axsl:template><axsl:template match="text()" priority="-1" mode="M7"/><axsl:template match="@*|node()" priority="-2" mode="M7"><axsl:apply-templates select="@*|*" mode="M7"/></axsl:template>

<!--PATTERN schematron-constraint-att-datable-w3c-when-2-->


	<!--RULE -->
<axsl:template match="tei:*[@when]" priority="1000" mode="M8"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:*[@when]"/>

		<!--REPORT nonfatal-->
<axsl:if test="@notBefore|@notAfter|@from|@to"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@notBefore|@notAfter|@from|@to"><axsl:attribute name="role">nonfatal</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>The @when attribute cannot be used with any other att.datable.w3c attributes.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M8"/></axsl:template><axsl:template match="text()" priority="-1" mode="M8"/><axsl:template match="@*|node()" priority="-2" mode="M8"><axsl:apply-templates select="@*|*" mode="M8"/></axsl:template>

<!--PATTERN schematron-constraint-att-datable-w3c-from-3-->


	<!--RULE -->
<axsl:template match="tei:*[@from]" priority="1000" mode="M9"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:*[@from]"/>

		<!--REPORT nonfatal-->
<axsl:if test="@notBefore"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@notBefore"><axsl:attribute name="role">nonfatal</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>The @from and @notBefore attributes cannot be used together.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M9"/></axsl:template><axsl:template match="text()" priority="-1" mode="M9"/><axsl:template match="@*|node()" priority="-2" mode="M9"><axsl:apply-templates select="@*|*" mode="M9"/></axsl:template>

<!--PATTERN schematron-constraint-att-datable-w3c-to-4-->


	<!--RULE -->
<axsl:template match="tei:*[@to]" priority="1000" mode="M10"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:*[@to]"/>

		<!--REPORT nonfatal-->
<axsl:if test="@notAfter"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@notAfter"><axsl:attribute name="role">nonfatal</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>The @to and @notAfter attributes cannot be used together.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M10"/></axsl:template><axsl:template match="text()" priority="-1" mode="M10"/><axsl:template match="@*|node()" priority="-2" mode="M10"><axsl:apply-templates select="@*|*" mode="M10"/></axsl:template>

<!--PATTERN schematron-constraint-only_1_ODD_source-5-->


	<!--RULE -->
<axsl:template match="tei:*[@source]" priority="1000" mode="M11"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:*[@source]"/><axsl:variable name="srcs" select="tokenize( normalize-space(@source),' ')"/>

		<!--REPORT -->
<axsl:if test="(   self::tei:classRef                                 | self::tei:dataRef                                 | self::tei:elementRef                                 | self::tei:macroRef                                 | self::tei:moduleRef                                 | self::tei:schemaSpec )                                   and                                   $srcs[2]"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="( self::tei:classRef | self::tei:dataRef | self::tei:elementRef | self::tei:macroRef | self::tei:moduleRef | self::tei:schemaSpec ) and $srcs[2]"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> When used on a schema description element (like &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt;), the @source attribute should have only 1 value. (This one has <axsl:text/><axsl:value-of select="count($srcs)"/><axsl:text/>.)</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M11"/></axsl:template><axsl:template match="text()" priority="-1" mode="M11"/><axsl:template match="@*|node()" priority="-2" mode="M11"><axsl:apply-templates select="@*|*" mode="M11"/></axsl:template>

<!--PATTERN schematron-constraint-targetLang-6-->


	<!--RULE -->
<axsl:template match="tei:*[not(self::tei:schemaSpec)][@targetLang]" priority="1000" mode="M12"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:*[not(self::tei:schemaSpec)][@targetLang]"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="@target"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@target"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>@targetLang should only be used on &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt; if @target is specified.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M12"/></axsl:template><axsl:template match="text()" priority="-1" mode="M12"/><axsl:template match="@*|node()" priority="-2" mode="M12"><axsl:apply-templates select="@*|*" mode="M12"/></axsl:template>

<!--PATTERN schematron-constraint-spanTo-points-to-following-7-->


	<!--RULE -->
<axsl:template match="tei:*[ starts-with( @spanTo, '#') ]" priority="1000" mode="M13"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:*[ starts-with( @spanTo, '#') ]"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="id( substring( @spanTo, 2 ) ) &gt;&gt; ."/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="id( substring( @spanTo, 2 ) ) &gt;&gt; ."><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The element indicated by @spanTo (<axsl:text/><axsl:value-of select="@spanTo"/><axsl:text/>) must follow the current &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt; element.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M13"/></axsl:template><axsl:template match="text()" priority="-1" mode="M13"/><axsl:template match="@*|node()" priority="-2" mode="M13"><axsl:apply-templates select="@*|*" mode="M13"/></axsl:template>

<!--PATTERN schematron-constraint-schemeVersionRequiresScheme-8-->


	<!--RULE -->
<axsl:template match="tei:*[@schemeVersion]" priority="1000" mode="M14"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:*[@schemeVersion]"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="@scheme and not(@scheme eq 'free')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@scheme and not(@scheme eq 'free')"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> @schemeVersion can only be used if @scheme is specified.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M14"/></axsl:template><axsl:template match="text()" priority="-1" mode="M14"/><axsl:template match="@*|node()" priority="-2" mode="M14"><axsl:apply-templates select="@*|*" mode="M14"/></axsl:template>

<!--PATTERN schematron-constraint-subtypeTyped-9-->


	<!--RULE -->
<axsl:template match="tei:*[@subtype]" priority="1000" mode="M15"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:*[@subtype]"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="@type"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@type"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt; element should not be categorized in detail with @subtype unless also categorized in general with @type.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M15"/></axsl:template><axsl:template match="text()" priority="-1" mode="M15"/><axsl:template match="@*|node()" priority="-2" mode="M15"><axsl:apply-templates select="@*|*" mode="M15"/></axsl:template>

<!--PATTERN schematron-constraint-calendar_attr_on_empty_element-10-->


	<!--RULE -->
<axsl:template match="tei:*[@calendar]" priority="1000" mode="M16"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:*[@calendar]"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="string-length( normalize-space(.) ) gt 0"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="string-length( normalize-space(.) ) gt 0"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> @calendar indicates one or more systems or calendars to which the date represented by the content of this element belongs, but this &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt; element has no textual content.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M16"/></axsl:template><axsl:template match="text()" priority="-1" mode="M16"/><axsl:template match="@*|node()" priority="-2" mode="M16"><axsl:apply-templates select="@*|*" mode="M16"/></axsl:template>

<!--PATTERN schematron-constraint-abstractModel-structure-p-in-ab-or-p-11-->


	<!--RULE -->
<axsl:template match="tei:p" priority="1000" mode="M17"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:p"/>

		<!--REPORT -->
<axsl:if test="(ancestor::tei:ab or ancestor::tei:p) and                        not( ancestor::tei:floatingText                           | parent::tei:exemplum                           | parent::tei:item                           | parent::tei:note                           | parent::tei:q                           | parent::tei:quote                           | parent::tei:remarks                           | parent::tei:said                           | parent::tei:sp                           | parent::tei:stage                           | parent::tei:cell                           | parent::tei:figure )"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="(ancestor::tei:ab or ancestor::tei:p) and not( ancestor::tei:floatingText | parent::tei:exemplum | parent::tei:item | parent::tei:note | parent::tei:q | parent::tei:quote | parent::tei:remarks | parent::tei:said | parent::tei:sp | parent::tei:stage | parent::tei:cell | parent::tei:figure )"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Abstract model violation: Paragraphs may not occur inside other paragraphs or &lt;ab&gt; elements.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M17"/></axsl:template><axsl:template match="text()" priority="-1" mode="M17"/><axsl:template match="@*|node()" priority="-2" mode="M17"><axsl:apply-templates select="@*|*" mode="M17"/></axsl:template>

<!--PATTERN schematron-constraint-abstractModel-structure-p-in-l-12-->


	<!--RULE -->
<axsl:template match="tei:l//tei:p" priority="1000" mode="M18"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:l//tei:p"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="ancestor::tei:floatingText | parent::tei:figure | parent::tei:note"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="ancestor::tei:floatingText | parent::tei:figure | parent::tei:note"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Abstract model violation: Metrical lines (&lt;l&gt; elements) may not contain higher-level structural elements such as &lt;div&gt;, &lt;p&gt;, or &lt;ab&gt;, unless &lt;p&gt; is a child of &lt;figure&gt; or &lt;note&gt;, or is a descendant of &lt;floatingText&gt;.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M18"/></axsl:template><axsl:template match="text()" priority="-1" mode="M18"/><axsl:template match="@*|node()" priority="-2" mode="M18"><axsl:apply-templates select="@*|*" mode="M18"/></axsl:template>

<!--PATTERN schematron-constraint-deprecationInfo-only-in-deprecated-13-->


	<!--RULE -->
<axsl:template match="tei:desc[ @type eq 'deprecationInfo']" priority="1000" mode="M19"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:desc[ @type eq 'deprecationInfo']"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="../@validUntil"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="../@validUntil"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>Information about a deprecation should only be present in a specification element that is being deprecated: that is, only an element that has a @validUntil attribute should have a child &lt;desc type="deprecationInfo"&gt;.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M19"/></axsl:template><axsl:template match="text()" priority="-1" mode="M19"/><axsl:template match="@*|node()" priority="-2" mode="M19"><axsl:apply-templates select="@*|*" mode="M19"/></axsl:template>

<!--PATTERN schematron-constraint-rt-target-not-span-14-->


	<!--RULE -->
<axsl:template match="tei:rt/@target" priority="1000" mode="M20"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:rt/@target"/>

		<!--REPORT -->
<axsl:if test="../@from | ../@to"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="../@from | ../@to"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>When @target is present, neither @from nor @to should be.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M20"/></axsl:template><axsl:template match="text()" priority="-1" mode="M20"/><axsl:template match="@*|node()" priority="-2" mode="M20"><axsl:apply-templates select="@*|*" mode="M20"/></axsl:template>

<!--PATTERN schematron-constraint-rt-from-15-->


	<!--RULE -->
<axsl:template match="tei:rt/@from" priority="1000" mode="M21"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:rt/@from"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="../@to"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="../@to"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>When @from is present, the @to attribute of &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt; is required.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M21"/></axsl:template><axsl:template match="text()" priority="-1" mode="M21"/><axsl:template match="@*|node()" priority="-2" mode="M21"><axsl:apply-templates select="@*|*" mode="M21"/></axsl:template>

<!--PATTERN schematron-constraint-rt-to-16-->


	<!--RULE -->
<axsl:template match="tei:rt/@to" priority="1000" mode="M22"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:rt/@to"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="../@from"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="../@from"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>When @to is present, the @from attribute of &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt; is required.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M22"/></axsl:template><axsl:template match="text()" priority="-1" mode="M22"/><axsl:template match="@*|node()" priority="-2" mode="M22"><axsl:apply-templates select="@*|*" mode="M22"/></axsl:template>

<!--PATTERN schematron-constraint-ptrAtts-17-->


	<!--RULE -->
<axsl:template match="tei:ptr" priority="1000" mode="M23"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:ptr"/>

		<!--REPORT -->
<axsl:if test="@target and @cRef"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@target and @cRef"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>Only one of the attributes @target and @cRef may be supplied on &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt;.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M23"/></axsl:template><axsl:template match="text()" priority="-1" mode="M23"/><axsl:template match="@*|node()" priority="-2" mode="M23"><axsl:apply-templates select="@*|*" mode="M23"/></axsl:template>

<!--PATTERN schematron-constraint-refAtts-18-->


	<!--RULE -->
<axsl:template match="tei:ref" priority="1000" mode="M24"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:ref"/>

		<!--REPORT -->
<axsl:if test="@target and @cRef"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@target and @cRef"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>Only one of the attributes @target and @cRef may be supplied on &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt;.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M24"/></axsl:template><axsl:template match="text()" priority="-1" mode="M24"/><axsl:template match="@*|node()" priority="-2" mode="M24"><axsl:apply-templates select="@*|*" mode="M24"/></axsl:template>

<!--PATTERN schematron-constraint-gloss-list-must-have-labels-19-->


	<!--RULE -->
<axsl:template match="tei:list[@type='gloss']" priority="1000" mode="M25"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:list[@type='gloss']"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="tei:label"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="tei:label"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The content of a "gloss" list should include a sequence of one or more pairs of a &lt;label&gt; element followed by an &lt;item&gt; element.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M25"/></axsl:template><axsl:template match="text()" priority="-1" mode="M25"/><axsl:template match="@*|node()" priority="-2" mode="M25"><axsl:apply-templates select="@*|*" mode="M25"/></axsl:template>

<!--PATTERN schematron-constraint-targetorcontent1-20-->


	<!--RULE -->
<axsl:template match="tei:relatedItem" priority="1000" mode="M26"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:relatedItem"/>

		<!--REPORT -->
<axsl:if test="@target and count( child::* ) &gt; 0"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@target and count( child::* ) &gt; 0"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>If the @target attribute on <axsl:text/><axsl:value-of select="name(.)"/><axsl:text/> is used, the relatedItem element must be empty.</svrl:text></svrl:successful-report></axsl:if>

		<!--ASSERT -->
<axsl:choose><axsl:when test="@target or child::*"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@target or child::*"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>A relatedItem element should have either a @target attribute or a child element to indicate the related bibliographic item.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M26"/></axsl:template><axsl:template match="text()" priority="-1" mode="M26"/><axsl:template match="@*|node()" priority="-2" mode="M26"><axsl:apply-templates select="@*|*" mode="M26"/></axsl:template>

<!--PATTERN schematron-constraint-antilabe-part-sequence-21-->


	<!--RULE -->
<axsl:template match="tei:l[@part='I']" priority="1000" mode="M27"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:l[@part='I']"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="following::tei:l[1]/@part = ('M', 'F')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="following::tei:l[1]/@part = ('M', 'F')"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> A verse line with part="I" (initial part of an antilabe) must be followed by a verse line with part="M" or part="F".</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M27"/></axsl:template><axsl:template match="text()" priority="-1" mode="M27"/><axsl:template match="@*|node()" priority="-2" mode="M27"><axsl:apply-templates select="@*|*" mode="M27"/></axsl:template>

<!--PATTERN schematron-constraint-antilabe-part-sequence-22-->


	<!--RULE -->
<axsl:template match="tei:l[@part='M']" priority="1000" mode="M28"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:l[@part='M']"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="preceding::tei:l[1]/@part = ('I', 'M')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="preceding::tei:l[1]/@part = ('I', 'M')"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> A verse line with part="M" (medial part of an antilabe) must be preceded by a verse line with part="I" or part="M".</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="following::tei:l[1]/@part = ('M', 'F')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="following::tei:l[1]/@part = ('M', 'F')"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> A verse line with part="M" (medial part of an antilabe) must be followed by a verse line with part="M" or part="F".</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M28"/></axsl:template><axsl:template match="text()" priority="-1" mode="M28"/><axsl:template match="@*|node()" priority="-2" mode="M28"><axsl:apply-templates select="@*|*" mode="M28"/></axsl:template>

<!--PATTERN schematron-constraint-antilabe-part-sequence-23-->


	<!--RULE -->
<axsl:template match="tei:l[@part='F']" priority="1000" mode="M29"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:l[@part='F']"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="preceding::tei:l[1]/@part = ('I', 'M')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="preceding::tei:l[1]/@part = ('I', 'M')"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> A verse line with part="F" (final part of an antilabe) must be preceded by a verse line with part="I" or part="M".</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M29"/></axsl:template><axsl:template match="text()" priority="-1" mode="M29"/><axsl:template match="@*|node()" priority="-2" mode="M29"><axsl:apply-templates select="@*|*" mode="M29"/></axsl:template>

<!--PATTERN schematron-constraint-abstractModel-structure-l-in-l-24-->


	<!--RULE -->
<axsl:template match="tei:l" priority="1000" mode="M30"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:l"/>

		<!--REPORT -->
<axsl:if test="ancestor::tei:l[not(.//tei:note//tei:l[. = current()])]"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="ancestor::tei:l[not(.//tei:note//tei:l[. = current()])]"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>Abstract model violation: Metrical lines (&lt;l&gt; elements) may not contain &lt;l&gt; or &lt;lg&gt; elements.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M30"/></axsl:template><axsl:template match="text()" priority="-1" mode="M30"/><axsl:template match="@*|node()" priority="-2" mode="M30"><axsl:apply-templates select="@*|*" mode="M30"/></axsl:template>

<!--PATTERN schematron-constraint-atleast1oflggapl-25-->


	<!--RULE -->
<axsl:template match="tei:lg" priority="1000" mode="M31"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:lg"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="count(descendant::tei:lg|descendant::tei:l|descendant::tei:gap) &gt; 0"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="count(descendant::tei:lg|descendant::tei:l|descendant::tei:gap) &gt; 0"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>An &lt;lg&gt; element must contain at least one child &lt;l&gt;, &lt;lg&gt;, or &lt;gap&gt; element.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M31"/></axsl:template><axsl:template match="text()" priority="-1" mode="M31"/><axsl:template match="@*|node()" priority="-2" mode="M31"><axsl:apply-templates select="@*|*" mode="M31"/></axsl:template>

<!--PATTERN schematron-constraint-abstractModel-structure-lg-in-l-26-->


	<!--RULE -->
<axsl:template match="tei:lg" priority="1000" mode="M32"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:lg"/>

		<!--REPORT -->
<axsl:if test="ancestor::tei:l[not(.//tei:note//tei:lg[. = current()])]"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="ancestor::tei:l[not(.//tei:note//tei:lg[. = current()])]"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>Abstract model violation: Lines may not contain line groups.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M32"/></axsl:template><axsl:template match="text()" priority="-1" mode="M32"/><axsl:template match="@*|node()" priority="-2" mode="M32"><axsl:apply-templates select="@*|*" mode="M32"/></axsl:template>

<!--PATTERN schematron-constraint-network_sp_with_who_attr-27-->


	<!--RULE -->
<axsl:template match="tei:sp" priority="1000" mode="M33"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:sp"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="@who"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@who"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> A speech 'sp' without an attribute '@who' is not used when extracting the network. Consider linking the speech act to a speaking character ('person') in the 'particDesc'.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M33"/></axsl:template><axsl:template match="text()" priority="-1" mode="M33"/><axsl:template match="@*|node()" priority="-2" mode="M33"><axsl:apply-templates select="@*|*" mode="M33"/></axsl:template>

<!--PATTERN schematron-constraint-network_unlinked_sp-28-->


	<!--RULE -->
<axsl:template match="tei:sp[@who]" priority="1000" mode="M34"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:sp[@who]"/><axsl:variable name="refs" select="tokenize(normalize-space(@who), '\s+')"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="every $r in $refs satisfies starts-with($r, '#')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="every $r in $refs satisfies starts-with($r, '#')"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> References in @who must start with "#".</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:variable name="local-ids" select="for $r in $refs return replace($r,'#','')"/><axsl:variable name="valid-ids" select="ancestor::tei:TEI//tei:particDesc//(tei:person|tei:personGrp)[@xml:id]/@xml:id"/><axsl:variable name="missing" select="distinct-values($local-ids[not(. = $valid-ids)])"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="empty($missing)"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="empty($missing)"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> One or more @who values do not refer to valid IDs in particDesc: <axsl:text/><axsl:value-of select="$missing"/><axsl:text/>
         </svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M34"/></axsl:template><axsl:template match="text()" priority="-1" mode="M34"/><axsl:template match="@*|node()" priority="-2" mode="M34"><axsl:apply-templates select="@*|*" mode="M34"/></axsl:template>

<!--PATTERN schematron-constraint-play_sub_title-29-->


	<!--RULE -->
<axsl:template match="tei:titleStmt[count(tei:title[not(@xml:lang or @type)]) &gt; 1]" priority="1000" mode="M35"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:titleStmt[count(tei:title[not(@xml:lang or @type)]) &gt; 1]"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="tei:title[not(@xml:lang) and @type = 'sub']"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="tei:title[not(@xml:lang) and @type = 'sub']"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> When using multiple &lt;title&gt; elements consider marking subtitles with a @type "sub".</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M35"/></axsl:template><axsl:template match="text()" priority="-1" mode="M35"/><axsl:template match="@*|node()" priority="-2" mode="M35"><axsl:apply-templates select="@*|*" mode="M35"/></axsl:template>

<!--PATTERN schematron-constraint-corpus_xml_corpus_name-30-->


	<!--RULE -->
<axsl:template match="/(tei:teiCorpus|tei:dracorCorpus)/tei:teiHeader/tei:fileDesc/tei:publicationStmt" priority="1000" mode="M36"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="/(tei:teiCorpus|tei:dracorCorpus)/tei:teiHeader/tei:fileDesc/tei:publicationStmt"/>

		<!--ASSERT critical-->
<axsl:choose><axsl:when test="tei:idno[not(@type) or (@type eq 'URI' and @xml:base='https://dracor.org/')]"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="tei:idno[not(@type) or (@type eq 'URI' and @xml:base='https://dracor.org/')]"><axsl:attribute name="role">critical</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The corpus.xml must define the corpus name in an &lt;idno&gt; with no @type attribute, e.g. &lt;idno&gt;ger&lt;/idno&gt;.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M36"/></axsl:template><axsl:template match="text()" priority="-1" mode="M36"/><axsl:template match="@*|node()" priority="-2" mode="M36"><axsl:apply-templates select="@*|*" mode="M36"/></axsl:template>

<!--PATTERN schematron-constraint-corpus_xml_corpus_name_syntax-31-->


	<!--RULE -->
<axsl:template match="/(tei:teiCorpus|tei:dracorCorpus)/tei:teiHeader/tei:fileDesc/tei:publicationStmt/tei:idno[not(@type) or (@type eq 'URI' and @xml:base='https://dracor.org/')]" priority="1000" mode="M37"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="/(tei:teiCorpus|tei:dracorCorpus)/tei:teiHeader/tei:fileDesc/tei:publicationStmt/tei:idno[not(@type) or (@type eq 'URI' and @xml:base='https://dracor.org/')]"/>

		<!--ASSERT critical-->
<axsl:choose><axsl:when test="matches(., '^[a-z]+$')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="matches(., '^[a-z]+$')"><axsl:attribute name="role">critical</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The corpus name must consist of lowercase ASCII characters only.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M37"/></axsl:template><axsl:template match="text()" priority="-1" mode="M37"/><axsl:template match="@*|node()" priority="-2" mode="M37"><axsl:apply-templates select="@*|*" mode="M37"/></axsl:template>

<!--PATTERN schematron-constraint-corpus_xml_repository_url-32-->


	<!--RULE -->
<axsl:template match="/(tei:teiCorpus|tei:dracorCorpus)/tei:teiHeader/tei:fileDesc/tei:publicationStmt" priority="1000" mode="M38"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="/(tei:teiCorpus|tei:dracorCorpus)/tei:teiHeader/tei:fileDesc/tei:publicationStmt"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="tei:ref[@type eq 'repo']/@target or tei:idno[@type eq 'repo']"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="tei:ref[@type eq 'repo']/@target or tei:idno[@type eq 'repo']"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The corpus.xml should specify the GitHub repository of the corpus in the @target attribute of a &lt;ref&gt; element of @type "repo".</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M38"/></axsl:template><axsl:template match="text()" priority="-1" mode="M38"/><axsl:template match="@*|node()" priority="-2" mode="M38"><axsl:apply-templates select="@*|*" mode="M38"/></axsl:template>

<!--PATTERN schematron-constraint-corpus_xml_deprecation-33-->


	<!--RULE -->
<axsl:template match="/(tei:teiCorpus|tei:dracorCorpus)/tei:teiHeader/tei:fileDesc/tei:publicationStmt/tei:idno" priority="1000" mode="M39"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="/(tei:teiCorpus|tei:dracorCorpus)/tei:teiHeader/tei:fileDesc/tei:publicationStmt/tei:idno"/>

		<!--REPORT warning-->
<axsl:if test="@type eq 'repo'"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@type eq 'repo'"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The use of &lt;idno&gt; to specify the corpus repository is deprecated. Use a &lt;ref&gt; element with @type "repo" instead.</svrl:text></svrl:successful-report></axsl:if>

		<!--REPORT warning-->
<axsl:if test="@type eq 'URI' and @xml:base='https://dracor.org/'"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@type eq 'URI' and @xml:base='https://dracor.org/'"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The use of an &lt;idno&gt; with @type eq "URI" and @xml:base to specify the corpus name is deprecated. Use an &lt;idno&gt; with no attributes instead.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M39"/></axsl:template><axsl:template match="text()" priority="-1" mode="M39"/><axsl:template match="@*|node()" priority="-2" mode="M39"><axsl:apply-templates select="@*|*" mode="M39"/></axsl:template>

<!--PATTERN schematron-constraint-idno_wikidata_qid-34-->


	<!--RULE -->
<axsl:template match="tei:idno[@type eq 'wikidata']" priority="1000" mode="M40"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:idno[@type eq 'wikidata']"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="matches(normalize-space(.), '^Q[1-9]\d*$')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="matches(normalize-space(.), '^Q[1-9]\d*$')"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The content of an &lt;idno type="wikidata"&gt; must be a Wikidata QID, e.g. "Q42", not a full URL.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M40"/></axsl:template><axsl:template match="text()" priority="-1" mode="M40"/><axsl:template match="@*|node()" priority="-2" mode="M40"><axsl:apply-templates select="@*|*" mode="M40"/></axsl:template>

<!--PATTERN schematron-constraint-licence_target_url-35-->


	<!--RULE -->
<axsl:template match="tei:licence" priority="1000" mode="M41"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:licence"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="@target"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@target"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Consider providing the URL to the full licence text in a @target attribute.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M41"/></axsl:template><axsl:template match="text()" priority="-1" mode="M41"/><axsl:template match="@*|node()" priority="-2" mode="M41"><axsl:apply-templates select="@*|*" mode="M41"/></axsl:template>

<!--PATTERN schematron-constraint-digital_original_source_in_sourceDesc-36-->


	<!--RULE -->
<axsl:template match="tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc" priority="1000" mode="M42"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="tei:bibl[@type eq 'originalSource'] or tei:bibl[@type eq 'digitalSource']/tei:bibl[@type eq 'originalSource']"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="tei:bibl[@type eq 'originalSource'] or tei:bibl[@type eq 'digitalSource']/tei:bibl[@type eq 'originalSource']"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> A bibliographic reference to the original source is required. Use a &lt;bibl&gt; element of @type "originalSource".</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M42"/></axsl:template><axsl:template match="text()" priority="-1" mode="M42"/><axsl:template match="@*|node()" priority="-2" mode="M42"><axsl:apply-templates select="@*|*" mode="M42"/></axsl:template>

<!--PATTERN schematron-constraint-sources_count_and_nesting-37-->


	<!--RULE -->
<axsl:template match="tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc[tei:bibl]" priority="1000" mode="M43"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc[tei:bibl]"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="not(tei:bibl[@type eq 'digitalSource']/tei:bibl[@type eq 'originalSource'])"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="not(tei:bibl[@type eq 'digitalSource']/tei:bibl[@type eq 'originalSource'])"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Nesting digital and original source is deprecated. The &lt;bibl&gt; elements should be siblings.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="count(.//tei:bibl[@type eq 'digitalSource']) &lt; 2"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="count(.//tei:bibl[@type eq 'digitalSource']) &lt; 2"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> There is more than one digital source. The DraCor API will ignore any other than the first one.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="count(.//tei:bibl[@type eq 'originalSource']) &lt; 2"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="count(.//tei:bibl[@type eq 'originalSource']) &lt; 2"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> There is more than one original source. The DraCor API will ignore any other than the first one.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M43"/></axsl:template><axsl:template match="text()" priority="-1" mode="M43"/><axsl:template match="@*|node()" priority="-2" mode="M43"><axsl:apply-templates select="@*|*" mode="M43"/></axsl:template>

<!--PATTERN schematron-constraint-digital_source_use_ref-38-->


	<!--RULE -->
<axsl:template match="tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:bibl[@type eq 'digitalSource']" priority="1000" mode="M44"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:bibl[@type eq 'digitalSource']"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="tei:ref[@target]"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="tei:ref[@target]"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The digital source should use a &lt;ref&gt; element with a @target attribute to specify the digital source.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="not(tei:name and tei:idno[@type eq 'URL'])"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="not(tei:name and tei:idno[@type eq 'URL'])"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The use of &lt;idno&gt; with @type "URL" to specify the digital source is deprecated. Use a &lt;ref&gt; element instead.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M44"/></axsl:template><axsl:template match="text()" priority="-1" mode="M44"/><axsl:template match="@*|node()" priority="-2" mode="M44"><axsl:apply-templates select="@*|*" mode="M44"/></axsl:template>

<!--PATTERN schematron-constraint-digital_source_availability-39-->


	<!--RULE -->
<axsl:template match="tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:bibl[@type eq 'digitalSource']" priority="1000" mode="M45"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:bibl[@type eq 'digitalSource']"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="tei:availability"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="tei:availability"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The digital source should provide an &lt;availability&gt; element documenting its licensing and/or copyright status.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M45"/></axsl:template><axsl:template match="text()" priority="-1" mode="M45"/><axsl:template match="@*|node()" priority="-2" mode="M45"><axsl:apply-templates select="@*|*" mode="M45"/></axsl:template>

<!--PATTERN schematron-constraint-quotationContents-40-->


	<!--RULE -->
<axsl:template match="tei:quotation" priority="1000" mode="M46"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:quotation"/>

		<!--REPORT -->
<axsl:if test="not( @marks )  and  not( tei:p )"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="not( @marks ) and not( tei:p )"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> On &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt;, either the @marks attribute should be used, or a paragraph of description provided.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M46"/></axsl:template><axsl:template match="text()" priority="-1" mode="M46"/><axsl:template match="@*|node()" priority="-2" mode="M46"><axsl:apply-templates select="@*|*" mode="M46"/></axsl:template>

<!--PATTERN schematron-constraint-citestructure-outer-match-41-->


	<!--RULE -->
<axsl:template match="tei:citeStructure[not(parent::tei:citeStructure)]" priority="1000" mode="M47"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:citeStructure[not(parent::tei:citeStructure)]"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="starts-with(@match,'/')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="starts-with(@match,'/')"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>An XPath in @match on the outer &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt; must start with '/'.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M47"/></axsl:template><axsl:template match="text()" priority="-1" mode="M47"/><axsl:template match="@*|node()" priority="-2" mode="M47"><axsl:apply-templates select="@*|*" mode="M47"/></axsl:template>

<!--PATTERN schematron-constraint-citestructure-inner-match-42-->


	<!--RULE -->
<axsl:template match="tei:citeStructure[parent::tei:citeStructure]" priority="1000" mode="M48"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:citeStructure[parent::tei:citeStructure]"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="not(starts-with(@match,'/'))"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="not(starts-with(@match,'/'))"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>An XPath in @match must not start with '/' except on the outer &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt;.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M48"/></axsl:template><axsl:template match="text()" priority="-1" mode="M48"/><axsl:template match="@*|node()" priority="-2" mode="M48"><axsl:apply-templates select="@*|*" mode="M48"/></axsl:template>

<!--PATTERN schematron-constraint-xml_model_or_type_dracor_on_root_tei_element-43-->


	<!--RULE -->
<axsl:template match="/tei:TEI" priority="1000" mode="M49"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="/tei:TEI"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="@type = 'dracor' or /processing-instruction('xml-model')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@type = 'dracor' or /processing-instruction('xml-model')"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The root <axsl:text/><axsl:value-of select="name(.)"/><axsl:text/> element should have a @type="dracor" attribute if the schema is not reference in an xml-model PI.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="not(/processing-instruction('xml-model')) or (some $pi in /processing-instruction('xml-model')                           satisfies matches($pi, 'href\s*=\s*[&quot;'']https://dracor\.org/schema\.rng[&quot;'']'))"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="not(/processing-instruction('xml-model')) or (some $pi in /processing-instruction('xml-model') satisfies matches($pi, 'href\s*=\s*[&quot;'']https://dracor\.org/schema\.rng[&quot;'']'))"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The DraCor schema should be refrerenced as "https://dracor.org/schema.rng" when using a xml-model PI.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M49"/></axsl:template><axsl:template match="text()" priority="-1" mode="M49"/><axsl:template match="@*|node()" priority="-2" mode="M49"><axsl:apply-templates select="@*|*" mode="M49"/></axsl:template>

<!--PATTERN schematron-constraint-valid_dracor_ids_on_root_tei_element-44-->


	<!--RULE -->
<axsl:template match="tei:TEI" priority="1000" mode="M50"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:TEI"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="matches(./@xml:id,'^[a-z]+[0-9]{6}$')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="matches(./@xml:id,'^[a-z]+[0-9]{6}$')"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> For DraCor IDs we recommend the pattern ^[a-z]+[0-9]{6}$</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M50"/></axsl:template><axsl:template match="text()" priority="-1" mode="M50"/><axsl:template match="@*|node()" priority="-2" mode="M50"><axsl:apply-templates select="@*|*" mode="M50"/></axsl:template>

<!--PATTERN schematron-constraint-no_empty_content_bearing_elements-45-->


	<!--RULE -->
<axsl:template match="tei:title | tei:titlePart | tei:name                                  | tei:persName | tei:forename | tei:surname                                  | tei:addName | tei:genName | tei:roleName                                  | tei:author | tei:editor | tei:docAuthor                                  | tei:docTitle | tei:publisher | tei:pubPlace                                  | tei:speaker | tei:head | tei:role                                  | tei:roleDesc | tei:castItem | tei:rs                                  | tei:note | tei:keywords | tei:emph                                  | tei:foreign | tei:argument | tei:epigraph                                  | tei:dateline | tei:change | tei:edition                                  | tei:stage | tei:idno | tei:bibl" priority="1000" mode="M51"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:title | tei:titlePart | tei:name                                  | tei:persName | tei:forename | tei:surname                                  | tei:addName | tei:genName | tei:roleName                                  | tei:author | tei:editor | tei:docAuthor                                  | tei:docTitle | tei:publisher | tei:pubPlace                                  | tei:speaker | tei:head | tei:role                                  | tei:roleDesc | tei:castItem | tei:rs                                  | tei:note | tei:keywords | tei:emph                                  | tei:foreign | tei:argument | tei:epigraph                                  | tei:dateline | tei:change | tei:edition                                  | tei:stage | tei:idno | tei:bibl"/>

		<!--REPORT warning-->
<axsl:if test="not(normalize-space(.)) and not(*)"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="not(normalize-space(.)) and not(*)"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Element &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt; should not be empty.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M51"/></axsl:template><axsl:template match="text()" priority="-1" mode="M51"/><axsl:template match="@*|node()" priority="-2" mode="M51"><axsl:apply-templates select="@*|*" mode="M51"/></axsl:template>

<!--PATTERN schematron-constraint-no_empty_content_bearing_elements-46-->


	<!--RULE -->
<axsl:template match="tei:ref" priority="1000" mode="M52"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:ref"/>

		<!--REPORT warning-->
<axsl:if test="not(normalize-space(.)) and not(*) and not(@target)"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="not(normalize-space(.)) and not(*) and not(@target)"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Empty &lt;ref&gt; has no @target and no anchor text.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M52"/></axsl:template><axsl:template match="text()" priority="-1" mode="M52"/><axsl:template match="@*|node()" priority="-2" mode="M52"><axsl:apply-templates select="@*|*" mode="M52"/></axsl:template>

<!--PATTERN schematron-constraint-no_empty_content_bearing_elements-47-->


	<!--RULE -->
<axsl:template match="tei:date" priority="1000" mode="M53"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:date"/>

		<!--REPORT warning-->
<axsl:if test="not(normalize-space(.)) and not(*)                                     and not(@when|@from|@to|@notBefore|@notAfter)"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="not(normalize-space(.)) and not(*) and not(@when|@from|@to|@notBefore|@notAfter)"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Empty &lt;date&gt; should at least carry a date attribute (@when, @from, @to, @notBefore or @notAfter).</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M53"/></axsl:template><axsl:template match="text()" priority="-1" mode="M53"/><axsl:template match="@*|node()" priority="-2" mode="M53"><axsl:apply-templates select="@*|*" mode="M53"/></axsl:template>

<!--PATTERN schematron-constraint-network_check_basic_play_structure_sp-48-->


	<!--RULE -->
<axsl:template match="tei:body" priority="1000" mode="M54"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:body"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test=".//tei:sp"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test=".//tei:sp"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> A play should be structured in speech-acts using the element 'sp' for the API to be able to extract a network.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M54"/></axsl:template><axsl:template match="text()" priority="-1" mode="M54"/><axsl:template match="@*|node()" priority="-2" mode="M54"><axsl:apply-templates select="@*|*" mode="M54"/></axsl:template>

<!--PATTERN schematron-constraint-network_play_without_speaking_characters-49-->


	<!--RULE -->
<axsl:template match="tei:body[not(.//tei:sp)]" priority="1000" mode="M55"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:body[not(.//tei:sp)]"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test=".//tei:stage"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test=".//tei:stage"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> A drama that does not contain a speech-act 'sp', should at least contain a stage direction 'stage'.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M55"/></axsl:template><axsl:template match="text()" priority="-1" mode="M55"/><axsl:template match="@*|node()" priority="-2" mode="M55"><axsl:apply-templates select="@*|*" mode="M55"/></axsl:template>

<!--PATTERN schematron-constraint-abstractModel-structure-div-in-l-50-->


	<!--RULE -->
<axsl:template match="tei:l//tei:div" priority="1000" mode="M56"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:l//tei:div"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="ancestor::tei:floatingText"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="ancestor::tei:floatingText"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Abstract model violation: Metrical lines (&lt;l&gt; elements) may not contain higher-level structural elements such as &lt;div&gt;, unless &lt;div&gt; is a descendant of &lt;floatingText&gt;.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M56"/></axsl:template><axsl:template match="text()" priority="-1" mode="M56"/><axsl:template match="@*|node()" priority="-2" mode="M56"><axsl:apply-templates select="@*|*" mode="M56"/></axsl:template>

<!--PATTERN schematron-constraint-abstractModel-structure-div-in-ab-or-p-51-->


	<!--RULE -->
<axsl:template match="tei:div" priority="1000" mode="M57"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:div"/>

		<!--REPORT -->
<axsl:if test="(ancestor::tei:p or ancestor::tei:ab) and not(ancestor::tei:floatingText)"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="(ancestor::tei:p or ancestor::tei:ab) and not(ancestor::tei:floatingText)"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Abstract model violation: &lt;p&gt; and &lt;ab&gt; may not contain higher-level structural elements such as &lt;div&gt;, unless &lt;div&gt; is a descendant of &lt;floatingText&gt;.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M57"/></axsl:template><axsl:template match="text()" priority="-1" mode="M57"/><axsl:template match="@*|node()" priority="-2" mode="M57"><axsl:apply-templates select="@*|*" mode="M57"/></axsl:template>

<!--PATTERN schematron-constraint-linkTargets3-52-->


	<!--RULE -->
<axsl:template match="tei:link" priority="1000" mode="M58"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:link"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="contains(normalize-space(@target),' ')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="contains(normalize-space(@target),' ')"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>You must supply at least two values for @target on &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt;.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M58"/></axsl:template><axsl:template match="text()" priority="-1" mode="M58"/><axsl:template match="@*|node()" priority="-2" mode="M58"><axsl:apply-templates select="@*|*" mode="M58"/></axsl:template>

<!--PATTERN schematron-constraint-abstractModel-structure-ab-in-l-53-->


	<!--RULE -->
<axsl:template match="tei:l//tei:ab" priority="1000" mode="M59"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:l//tei:ab"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="ancestor::tei:floatingText | parent::tei:figure | parent::tei:note"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="ancestor::tei:floatingText | parent::tei:figure | parent::tei:note"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Abstract model violation: Metrical lines (&lt;l&gt; elements) may not contain higher-level divisions such as &lt;p&gt; or &lt;ab&gt;, unless &lt;ab&gt; is a child of &lt;figure&gt; or &lt;note&gt;, or is a descendant of &lt;floatingText&gt;.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M59"/></axsl:template><axsl:template match="text()" priority="-1" mode="M59"/><axsl:template match="@*|node()" priority="-2" mode="M59"><axsl:apply-templates select="@*|*" mode="M59"/></axsl:template>

<!--PATTERN schematron-constraint-joinTargets3-54-->


	<!--RULE -->
<axsl:template match="tei:join" priority="1000" mode="M60"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:join"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="contains( normalize-space( @target ),' ')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="contains( normalize-space( @target ),' ')"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> You must supply at least two values for @target on &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt;.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M60"/></axsl:template><axsl:template match="text()" priority="-1" mode="M60"/><axsl:template match="@*|node()" priority="-2" mode="M60"><axsl:apply-templates select="@*|*" mode="M60"/></axsl:template>

<!--PATTERN schematron-constraint-deprecate-standoff-wikidata-55-->


	<!--RULE -->
<axsl:template match="tei:standOff/tei:listRelation" priority="1000" mode="M61"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:standOff/tei:listRelation"/>

		<!--REPORT warning-->
<axsl:if test="./tei:relation[@name eq 'wikidata']"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="./tei:relation[@name eq 'wikidata']"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The use of standOff/listRelation/relation to encode the Wikidata ID is deprecated. Use a &lt;bibl type="wikidata"&gt; inside &lt;sourceDesc&gt; instead.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M61"/></axsl:template><axsl:template match="text()" priority="-1" mode="M61"/><axsl:template match="@*|node()" priority="-2" mode="M61"><axsl:apply-templates select="@*|*" mode="M61"/></axsl:template>

<!--PATTERN schematron-constraint-deprecate-standoff-events-56-->


	<!--RULE -->
<axsl:template match="tei:standOff/tei:listEvent" priority="1000" mode="M62"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:standOff/tei:listEvent"/>

		<!--REPORT warning-->
<axsl:if test="./tei:event[@type = ('premiere', 'print', 'written')]"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="./tei:event[@type = ('premiere', 'print', 'written')]"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The use of standOff/listEvent to encode the dates meta data is deprecated. Use a &lt;listEvent&gt; inside &lt;sourceDesc&gt; instead.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M62"/></axsl:template><axsl:template match="text()" priority="-1" mode="M62"/><axsl:template match="@*|node()" priority="-2" mode="M62"><axsl:apply-templates select="@*|*" mode="M62"/></axsl:template>

<!--PATTERN schematron-constraint-person_ana_wikidata_deprecation-57-->


	<!--RULE -->
<axsl:template match="tei:particDesc//tei:person[@ana]" priority="1000" mode="M63"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:particDesc//tei:person[@ana]"/>

		<!--REPORT warning-->
<axsl:if test="matches(@ana, 'wikidata\.org/(entity|wiki)/Q\d+$')"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="matches(@ana, 'wikidata\.org/(entity|wiki)/Q\d+$')"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Using @ana for Wikidata links on &lt;person&gt; is deprecated. Use &lt;idno type="wikidata"&gt;Q…&lt;/idno&gt; instead. Apply migration 007-ana-to-idno.xsl to update.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M63"/></axsl:template><axsl:template match="text()" priority="-1" mode="M63"/><axsl:template match="@*|node()" priority="-2" mode="M63"><axsl:apply-templates select="@*|*" mode="M63"/></axsl:template>

<!--PATTERN schematron-constraint-person_sex-58-->


	<!--RULE -->
<axsl:template match="tei:person[@sex]" priority="1000" mode="M64"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:person[@sex]"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="@sex = ('FEMALE', 'MALE', 'UNKNOWN')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@sex = ('FEMALE', 'MALE', 'UNKNOWN')"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The values for person/@sex supported by the DraCor API are "FEMALE", "MALE" and "UNKNOWN".</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M64"/></axsl:template><axsl:template match="text()" priority="-1" mode="M64"/><axsl:template match="@*|node()" priority="-2" mode="M64"><axsl:apply-templates select="@*|*" mode="M64"/></axsl:template>

<!--PATTERN schematron-constraint-personGrp_ana_wikidata_deprecation-59-->


	<!--RULE -->
<axsl:template match="tei:particDesc//tei:personGrp[@ana]" priority="1000" mode="M65"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:particDesc//tei:personGrp[@ana]"/>

		<!--REPORT warning-->
<axsl:if test="matches(@ana, 'wikidata\.org/(entity|wiki)/Q\d+$')"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="matches(@ana, 'wikidata\.org/(entity|wiki)/Q\d+$')"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Using @ana for Wikidata links on &lt;personGrp&gt; is deprecated. Use &lt;idno type="wikidata"&gt;Q…&lt;/idno&gt; instead. Apply migration 007-ana-to-idno.xsl to update.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M65"/></axsl:template><axsl:template match="text()" priority="-1" mode="M65"/><axsl:template match="@*|node()" priority="-2" mode="M65"><axsl:apply-templates select="@*|*" mode="M65"/></axsl:template>

<!--PATTERN schematron-constraint-personGrp_sex-60-->


	<!--RULE -->
<axsl:template match="tei:personGrp[@sex]" priority="1000" mode="M66"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:personGrp[@sex]"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="every $t in tokenize(@sex) satisfies $t = ('FEMALE', 'MALE', 'UNKNOWN')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="every $t in tokenize(@sex) satisfies $t = ('FEMALE', 'MALE', 'UNKNOWN')"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The values for personGrp/@sex supported by the DraCor API are "FEMALE", "MALE" and "UNKNOWN".</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M66"/></axsl:template><axsl:template match="text()" priority="-1" mode="M66"/><axsl:template match="@*|node()" priority="-2" mode="M66"><axsl:apply-templates select="@*|*" mode="M66"/></axsl:template>

<!--PATTERN schematron-constraint-ref-or-key-or-name-61-->


	<!--RULE -->
<axsl:template match="tei:relation" priority="1000" mode="M67"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:relation"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="@ref or @key or @name"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@ref or @key or @name"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>One of the attributes @name, @ref or @key must be supplied.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M67"/></axsl:template><axsl:template match="text()" priority="-1" mode="M67"/><axsl:template match="@*|node()" priority="-2" mode="M67"><axsl:apply-templates select="@*|*" mode="M67"/></axsl:template>

<!--PATTERN schematron-constraint-active-mutual-62-->


	<!--RULE -->
<axsl:template match="tei:relation" priority="1000" mode="M68"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:relation"/>

		<!--REPORT -->
<axsl:if test="@active and @mutual"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@active and @mutual"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>Only one of the attributes @active and @mutual may be supplied.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M68"/></axsl:template><axsl:template match="text()" priority="-1" mode="M68"/><axsl:template match="@*|node()" priority="-2" mode="M68"><axsl:apply-templates select="@*|*" mode="M68"/></axsl:template>

<!--PATTERN schematron-constraint-active-passive-63-->


	<!--RULE -->
<axsl:template match="tei:relation" priority="1000" mode="M69"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:relation"/>

		<!--REPORT -->
<axsl:if test="@passive and not(@active)"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@passive and not(@active)"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>the attribute @passive may be supplied only if the attribute @active is supplied.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M69"/></axsl:template><axsl:template match="text()" priority="-1" mode="M69"/><axsl:template match="@*|node()" priority="-2" mode="M69"><axsl:apply-templates select="@*|*" mode="M69"/></axsl:template>

<!--PATTERN schematron-constraint-particdesc_person_id-64-->


	<!--RULE -->
<axsl:template match="tei:particDesc/tei:listPerson/tei:person | tei:particDesc/tei:listPerson/tei:personGrp" priority="1000" mode="M70"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:particDesc/tei:listPerson/tei:person | tei:particDesc/tei:listPerson/tei:personGrp"/>

		<!--ASSERT error-->
<axsl:choose><axsl:when test="@xml:id"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@xml:id"><axsl:attribute name="role">error</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Each &lt;person&gt; or &lt;personGrp&gt; element in &lt;particDesc&gt; must provide an @xml:id attribute.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M70"/></axsl:template><axsl:template match="text()" priority="-1" mode="M70"/><axsl:template match="@*|node()" priority="-2" mode="M70"><axsl:apply-templates select="@*|*" mode="M70"/></axsl:template>

<!--PATTERN schematron-constraint-particdesc_person_id_format-65-->


	<!--RULE -->
<axsl:template match="tei:particDesc/tei:listPerson/tei:*[@xml:id]" priority="1000" mode="M71"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:particDesc/tei:listPerson/tei:*[@xml:id]"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="matches(@xml:id, '^[a-z]([-_a-z0-9]*[a-z0-9])?$')"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="matches(@xml:id, '^[a-z]([-_a-z0-9]*[a-z0-9])?$')"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The @xml:id in &lt;particDesc&gt; should follow the DraCor rules for identifiers. See section "Identifiers" of the guidelines.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M71"/></axsl:template><axsl:template match="text()" priority="-1" mode="M71"/><axsl:template match="@*|node()" priority="-2" mode="M71"><axsl:apply-templates select="@*|*" mode="M71"/></axsl:template>

<!--PATTERN schematron-constraint-noNestedS-66-->


	<!--RULE -->
<axsl:template match="tei:s" priority="1000" mode="M72"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:s"/>

		<!--REPORT -->
<axsl:if test="tei:s"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="tei:s"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>You may not nest one &lt;s&gt; element within another: use &lt;seg&gt; instead.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M72"/></axsl:template><axsl:template match="text()" priority="-1" mode="M72"/><axsl:template match="@*|node()" priority="-2" mode="M72"><axsl:apply-templates select="@*|*" mode="M72"/></axsl:template>

<!--PATTERN schematron-constraint-target-from-67-->


	<!--RULE -->
<axsl:template match="tei:span" priority="1000" mode="M73"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:span"/>

		<!--REPORT -->
<axsl:if test="@from and @target"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@from and @target"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Only one of the attributes @target and @from may be supplied on &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt;.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M73"/></axsl:template><axsl:template match="text()" priority="-1" mode="M73"/><axsl:template match="@*|node()" priority="-2" mode="M73"><axsl:apply-templates select="@*|*" mode="M73"/></axsl:template>

<!--PATTERN schematron-constraint-targetto-68-->


	<!--RULE -->
<axsl:template match="tei:span" priority="1000" mode="M74"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:span"/>

		<!--REPORT -->
<axsl:if test="@to and @target"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@to and @target"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Only one of the attributes @target and @to may be supplied on &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt;.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M74"/></axsl:template><axsl:template match="text()" priority="-1" mode="M74"/><axsl:template match="@*|node()" priority="-2" mode="M74"><axsl:apply-templates select="@*|*" mode="M74"/></axsl:template>

<!--PATTERN schematron-constraint-tonotfrom-69-->


	<!--RULE -->
<axsl:template match="tei:span" priority="1000" mode="M75"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:span"/>

		<!--REPORT -->
<axsl:if test="@to and not(@from)"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@to and not(@from)"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> If @to is supplied on &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt;, @from must be supplied as well.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M75"/></axsl:template><axsl:template match="text()" priority="-1" mode="M75"/><axsl:template match="@*|node()" priority="-2" mode="M75"><axsl:apply-templates select="@*|*" mode="M75"/></axsl:template>

<!--PATTERN schematron-constraint-tofrom-70-->


	<!--RULE -->
<axsl:template match="tei:span" priority="1000" mode="M76"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:span"/>

		<!--REPORT -->
<axsl:if test="contains(normalize-space(@to),' ') or contains(normalize-space(@from),' ')"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="contains(normalize-space(@to),' ') or contains(normalize-space(@from),' ')"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The attributes @to and @from on &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt; may each contain only a single value.</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M76"/></axsl:template><axsl:template match="text()" priority="-1" mode="M76"/><axsl:template match="@*|node()" priority="-2" mode="M76"><axsl:apply-templates select="@*|*" mode="M76"/></axsl:template>

<!--PATTERN schematron-constraint-addSpan-requires-spanTo-71-->


	<!--RULE -->
<axsl:template match="tei:addSpan" priority="1000" mode="M77"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:addSpan"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="@spanTo"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@spanTo"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>The @spanTo attribute of &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt; is required.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M77"/></axsl:template><axsl:template match="text()" priority="-1" mode="M77"/><axsl:template match="@*|node()" priority="-2" mode="M77"><axsl:apply-templates select="@*|*" mode="M77"/></axsl:template>

<!--PATTERN schematron-constraint-damageSpan-requires-spanTo-73-->


	<!--RULE -->
<axsl:template match="tei:damageSpan" priority="1000" mode="M78"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:damageSpan"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="@spanTo"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@spanTo"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>The @spanTo attribute of &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt; is required.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M78"/></axsl:template><axsl:template match="text()" priority="-1" mode="M78"/><axsl:template match="@*|node()" priority="-2" mode="M78"><axsl:apply-templates select="@*|*" mode="M78"/></axsl:template>

<!--PATTERN schematron-constraint-delSpan-requires-spanTo-75-->


	<!--RULE -->
<axsl:template match="tei:delSpan" priority="1000" mode="M79"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:delSpan"/>

		<!--ASSERT -->
<axsl:choose><axsl:when test="@spanTo"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="@spanTo"><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text>The @spanTo attribute of &lt;<axsl:text/><axsl:value-of select="name(.)"/><axsl:text/>&gt; is required.</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M79"/></axsl:template><axsl:template match="text()" priority="-1" mode="M79"/><axsl:template match="@*|node()" priority="-2" mode="M79"><axsl:apply-templates select="@*|*" mode="M79"/></axsl:template>

<!--PATTERN schematron-constraint-play_id-77-->


	<!--RULE -->
<axsl:template match="/" priority="1000" mode="M80"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="/"/><axsl:variable name="play_id" select="/tei:TEI/@xml:id/string()"/>

		<!--REPORT information-->
<axsl:if test="/tei:TEI/@xml:id"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="/tei:TEI/@xml:id"><axsl:attribute name="role">information</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Supported API feature: play_id [value: <axsl:text/><axsl:value-of select="$play_id"/><axsl:text/>]</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M80"/></axsl:template><axsl:template match="text()" priority="-1" mode="M80"/><axsl:template match="@*|node()" priority="-2" mode="M80"><axsl:apply-templates select="@*|*" mode="M80"/></axsl:template>

<!--PATTERN schematron-constraint-play_wikidata_id-78-->


	<!--RULE -->
<axsl:template match="/" priority="1000" mode="M81"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="/"/><axsl:variable name="play_wikidata" select="/tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:bibl[@type eq 'wikidata']/tei:idno[1]/text()"/>

		<!--REPORT information-->
<axsl:if test="/tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:bibl[@type eq 'wikidata']/tei:idno[matches(normalize-space(.), '^Q[1-9]\d*$')]"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="/tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:bibl[@type eq 'wikidata']/tei:idno[matches(normalize-space(.), '^Q[1-9]\d*$')]"><axsl:attribute name="role">information</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Supported API feature: play_wikidata_id [value: <axsl:text/><axsl:value-of select="$play_wikidata"/><axsl:text/>]</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M81"/></axsl:template><axsl:template match="text()" priority="-1" mode="M81"/><axsl:template match="@*|node()" priority="-2" mode="M81"><axsl:apply-templates select="@*|*" mode="M81"/></axsl:template>

<!--PATTERN schematron-constraint-play_title-79-->


	<!--RULE -->
<axsl:template match="/" priority="1000" mode="M82"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="/"/><axsl:variable name="play_title" select="/tei:TEI/tei:teiHeader/tei:fileDesc/tei:titleStmt/tei:title[not(@type = 'sub') and not(@xml:lang or ./ancestor::tei:TEI/@xml:lang = @xml:lang)]/normalize-space()"/>

		<!--REPORT information-->
<axsl:if test="/tei:TEI/tei:teiHeader/tei:fileDesc/tei:titleStmt/tei:title[not(@type = 'sub') and not(@xml:lang or ./ancestor::tei:TEI/@xml:lang = @xml:lang)]"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="/tei:TEI/tei:teiHeader/tei:fileDesc/tei:titleStmt/tei:title[not(@type = 'sub') and not(@xml:lang or ./ancestor::tei:TEI/@xml:lang = @xml:lang)]"><axsl:attribute name="role">information</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Supported API feature: play_title [value: <axsl:text/><axsl:value-of select="$play_title"/><axsl:text/>]</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M82"/></axsl:template><axsl:template match="text()" priority="-1" mode="M82"/><axsl:template match="@*|node()" priority="-2" mode="M82"><axsl:apply-templates select="@*|*" mode="M82"/></axsl:template>

<!--PATTERN schematron-constraint-play_subtitle-80-->


	<!--RULE -->
<axsl:template match="/" priority="1000" mode="M83"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="/"/><axsl:variable name="play_subtitle" select="/tei:TEI/tei:teiHeader/tei:fileDesc/tei:titleStmt/tei:title[@type = 'sub' and not(@xml:lang or ./ancestor::tei:TEI/@xml:lang = @xml:lang)]/normalize-space()"/>

		<!--REPORT information-->
<axsl:if test="tei:TEI/tei:teiHeader/tei:fileDesc/tei:titleStmt/tei:title[@type='sub']"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="tei:TEI/tei:teiHeader/tei:fileDesc/tei:titleStmt/tei:title[@type='sub']"><axsl:attribute name="role">information</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Supported API feature: play_subtitle [value: <axsl:text/><axsl:value-of select="$play_subtitle"/><axsl:text/>]</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M83"/></axsl:template><axsl:template match="text()" priority="-1" mode="M83"/><axsl:template match="@*|node()" priority="-2" mode="M83"><axsl:apply-templates select="@*|*" mode="M83"/></axsl:template>

<!--PATTERN schematron-constraint-play_year_written-81-->


	<!--RULE -->
<axsl:template match="/" priority="1000" mode="M84"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="/"/><axsl:variable name="play_year_written" select="/tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:listEvent/tei:event[@type eq 'written']/@when/string()"/>

		<!--REPORT information-->
<axsl:if test="/tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:listEvent/tei:event[@type eq 'written']/@when"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="/tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:listEvent/tei:event[@type eq 'written']/@when"><axsl:attribute name="role">information</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Supported API feature: play_year_written [value: <axsl:text/><axsl:value-of select="$play_year_written"/><axsl:text/>]</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M84"/></axsl:template><axsl:template match="text()" priority="-1" mode="M84"/><axsl:template match="@*|node()" priority="-2" mode="M84"><axsl:apply-templates select="@*|*" mode="M84"/></axsl:template>

<!--PATTERN schematron-constraint-play_year_printed-82-->


	<!--RULE -->
<axsl:template match="/" priority="1000" mode="M85"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="/"/><axsl:variable name="play_year_printed" select="/tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:listEvent/tei:event[@type eq 'print']/@when/string()"/>

		<!--REPORT information-->
<axsl:if test="/tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:listEvent/tei:event[@type eq 'print']/@when"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="/tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:listEvent/tei:event[@type eq 'print']/@when"><axsl:attribute name="role">information</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Supported API feature: play_year_printed [value: <axsl:text/><axsl:value-of select="$play_year_printed"/><axsl:text/>]</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M85"/></axsl:template><axsl:template match="text()" priority="-1" mode="M85"/><axsl:template match="@*|node()" priority="-2" mode="M85"><axsl:apply-templates select="@*|*" mode="M85"/></axsl:template>

<!--PATTERN schematron-constraint-play_segments-83-->


	<!--RULE -->
<axsl:template match="/" priority="1000" mode="M86"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="/"/><axsl:variable name="num_segments" select="count(//tei:body//tei:div[.//tei:sp or .//tei:stage])"/>

		<!--REPORT information-->
<axsl:if test="//tei:body//tei:div[.//tei:sp or .//tei:stage]"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="//tei:body//tei:div[.//tei:sp or .//tei:stage]"><axsl:attribute name="role">information</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Supported API feature: play_segments [count: <axsl:text/><axsl:value-of select="$num_segments"/><axsl:text/>]</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M86"/></axsl:template><axsl:template match="text()" priority="-1" mode="M86"/><axsl:template match="@*|node()" priority="-2" mode="M86"><axsl:apply-templates select="@*|*" mode="M86"/></axsl:template>

<!--PATTERN schematron-constraint-encoding-hint_play_wikidata_id-84-->


	<!--RULE -->
<axsl:template match="tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:bibl[@type eq 'wikidata']" priority="1000" mode="M87"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="tei:TEI/tei:teiHeader/tei:fileDesc/tei:sourceDesc/tei:bibl[@type eq 'wikidata']"/>

		<!--ASSERT warning-->
<axsl:choose><axsl:when test="./tei:idno[matches(normalize-space(.), '^Q[1-9]\d*$')]"/><axsl:otherwise><svrl:failed-assert xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="./tei:idno[matches(normalize-space(.), '^Q[1-9]\d*$')]"><axsl:attribute name="role">warning</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> The Wikidata ID is expected to be wrapped in an &lt;idno&gt; element and must match the regular expression "Q[1-9]\d*".</svrl:text></svrl:failed-assert></axsl:otherwise></axsl:choose><axsl:apply-templates select="@*|*" mode="M87"/></axsl:template><axsl:template match="text()" priority="-1" mode="M87"/><axsl:template match="@*|node()" priority="-2" mode="M87"><axsl:apply-templates select="@*|*" mode="M87"/></axsl:template>

<!--PATTERN schematron-constraint-character_wikidata_id-85-->


	<!--RULE -->
<axsl:template match="/" priority="1000" mode="M88"><svrl:fired-rule xmlns:svrl="http://purl.oclc.org/dsdl/svrl" context="/"/>

		<!--REPORT information-->
<axsl:if test="//tei:particDesc//(tei:person|tei:personGrp)/tei:idno[@type eq 'wikidata'][matches(normalize-space(.), '^Q[1-9]\d*$')]"><svrl:successful-report xmlns:svrl="http://purl.oclc.org/dsdl/svrl" xmlns:schold="http://www.ascc.net/xml/schematron" test="//tei:particDesc//(tei:person|tei:personGrp)/tei:idno[@type eq 'wikidata'][matches(normalize-space(.), '^Q[1-9]\d*$')]"><axsl:attribute name="role">information</axsl:attribute><axsl:attribute name="location"><axsl:apply-templates select="." mode="schematron-get-full-path"/></axsl:attribute><svrl:text> Supported API feature: character_wikidata_id</svrl:text></svrl:successful-report></axsl:if><axsl:apply-templates select="@*|*" mode="M88"/></axsl:template><axsl:template match="text()" priority="-1" mode="M88"/><axsl:template match="@*|node()" priority="-2" mode="M88"><axsl:apply-templates select="@*|*" mode="M88"/></axsl:template></axsl:stylesheet>
