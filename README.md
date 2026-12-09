# ChatBlatt

### Explore Torah sources through search and a knowledge graph

ChatBlatt is an open-source research project, presented in the app as **Eitz Habinah**. It organizes Torah sources into passages and connects people, places, and other entities through relationships found in those passages.

[Explore the app](https://eitz-habina-prod.up.railway.app/) · [Developer documentation](control_docs/README.md)

<div align="center">

<a href="https://www.sefaria.org">
<img width="462" height="240" alt="Powered by Sefaria" src="https://github.com/user-attachments/assets/0495eb35-9ce9-40d7-9424-8a1f8910ca6b" />
</a>

</div>

## What you can explore

- **Search sources by meaning:** semantic search helps find passages even when they use different wording from the search query.
- **Search and browse entities:** explore people, places, nations, tribes, symbols, and their relationships.
- **Follow the connections:** use graph and tree views to explore relationships between entities.
- **Search numbers:** find occurrences of numbers and related units in the sources.
- **Check the sources:** results link back to source passages so you can review the text in context.

The app also provides an [MCP interface](https://eitz-habina-prod.up.railway.app/mcp) for accessing the project’s data with compatible AI tools.

## Sources and how it works

The current database covers the **Tanakh** and the **Babylonian Talmud**. Source texts are based on [Sefaria](https://www.sefaria.org/).

The project prepares passages and Hebrew and English search indexes, then uses language models to help extract entities, relationships, and metadata. Validation checks the extracted data before it is added to the database and linked back to source passages. Search uses the prepared database and indexes; it does not ask a language model to invent a new answer for each query.

## Limitations

This is an evolving proof-of-concept research project, and the database is incomplete. Extracted entities and relationships can be inaccurate, and validation may also filter out correct data. Please check findings against the linked source passages.

## Contributing

Contributions and feedback are welcome. For project architecture, development guidance, and technical references, see the [developer documentation](control_docs/README.md).

**Contact:** [EitzHabina@gmail.com](mailto:EitzHabina@gmail.com)

---

<div align="center">

**Made with ❤️ for Torah learning**

</div>
